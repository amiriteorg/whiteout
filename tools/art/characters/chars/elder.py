"""The Wayfarer's clips. The staff never leaves his right fist: where he stands it stands, planted on one spot of snow; when he walks it is set down with
the left foot and goes back under him exactly as fast as the ground does; when he hurries he carries it. Then the five that only he has."""
import numpy as np
from . import xf
from .arsenal import LAMP_BUTT
from .combat import at, twist, F_

REACH = .01 - LAMP_BUTT                # from the fist down to the tip
LOOPS = {"lean": 4.0, "sit_fire": 4.0}
SHOTS = {"point": 1.2, "lift_lamp": 1.4, "laugh": 1.5}
EVENTS = {"point": {"there": 13 * F_}, "lift_lamp": {"up": 16 * F_, "down": 38 * F_}}
PLANTED = ("idle", "idle_look", "talk", "talk_b", "interact", "sit", "downed", "revive", "lean", "point", "laugh", "sit_fire", "walk")       # the tip is on the ground (in walk: half the time)
SPOT = np.array([-.42, 0.0, .24])      # where it stands beside him, metres from the root


def swap(P):
    """The same movement with the other hand."""
    o = type(P)(P.F)
    for k, v in P.items():
        q = k.replace("_l.", "_#.").replace("_r.", "_l.").replace("_#.", "_r.")
        o[q] = -v if k.endswith((".yaw", ".roll")) and "_l." not in k and "_r." not in k or k == "hips.x" else v
    return o


def hold(P, hand, up, w=1.0):
    """Right fist round the staff at `hand`, the staff pointing along `up`. Arrays or single vectors, metres from the root."""
    F = P.F
    hand, up = np.broadcast_to(np.asarray(hand, float), (F, 3)), xf.unit(np.broadcast_to(np.asarray(up, float), (F, 3)))
    for i, a in enumerate("xyz"):
        P["grip_r." + a], P["grip_r.h" + a] = hand[:, i].copy(), up[:, i].copy()
    for k, v in {"grip_r.w": w, "grip_r.world": 1, "grip_r.auto": .85, "grip_r.on": 0, "fing_r.curl": 1, "arm_r.pout": .9, "arm_r.pdown": .9, "arm_r.pback": .4, "arm_r.shup": 2, "arm_r.shfwd": 4}.items():
        P[k] = np.broadcast_to(np.asarray(v, float), (F,)).copy()


def plant(P, tip=SPOT, up=(.055, 1, .02)):
    """The staff stands on the snow; he only holds on to it."""
    up = xf.unit(np.broadcast_to(np.asarray(up, float), (P.F, 3)))
    hold(P, np.asarray(tip, float) + up * REACH, up)


def lance(P, pitch, yaw=0.0):
    """Carried: the fist goes where the arm goes, the staff keeps its angle, 0 upright, 90 level; the tip stays out of the snow."""
    z = np.zeros(P.F)
    P["lance.w"], P["lance.pitch"], P["lance.yaw"], P["lance.butt"], P["fing_r.curl"] = z + 1, z + pitch, z + yaw, z + REACH, z + 1


def clips(rig, st, C, B, add, keyed):
    L, A = rig.L, rig.arm
    sm = xf.sm
    # ---- standing about: planted. What the others do with the right hand he does with the left
    for n in ("idle", "idle_look", "talk", "interact", "throw"):
        P, t, lp, dr = C[n]
        if n in ("talk", "interact", "throw"):
            P = swap(P)
            C[n] = (P, t, lp, dr)
        s = 2 * np.pi * t / t[-1]
        if n == "throw":
            lance(P, 24, -30)
        else:
            plant(P, up=np.stack([.055 + .012 * np.sin(s) * lp, np.ones(P.F), .02 + .010 * np.cos(s) * lp], -1))
    # ---- walking: set down with the left foot, passed, picked up behind him
    P, t, lp, dr = C["walk"]
    v, T, on = 2.8, t[-1], .5
    p = np.mod(t / T, 1.0)
    q = np.mod(p + .03, 1.0)
    z0, z1 = .60, .60 - v * T * on
    u = np.clip((q - on) / (1 - on), 0, 1)
    m = -v * T * (1 - on)
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, 3 * u ** 2 - 2 * u ** 3, u ** 3 - u ** 2
    tip = np.stack([np.full(P.F, -.42), np.where(q <= on, 0, .17 * np.sin(np.pi * u) ** 1.2), np.where(q <= on, z0 - v * T * q, h00 * z1 + h10 * m + h01 * z0 + h11 * m)], -1)
    hz = xf.pchip([0, .5, 1], [.40, .06, .40], q, True)
    hx = np.full(P.F, -.36)
    hand = np.stack([hx, tip[:, 1] + np.sqrt(REACH ** 2 - (hz - tip[:, 2]) ** 2 - (hx - tip[:, 0]) ** 2), hz], -1)
    hold(P, hand, hand - tip)
    # ---- backwards, sideways, turning: lifted a hand's breadth and taken along
    for n in ("walk_back", "strafe_l", "strafe_r", "turn_l", "turn_r"):
        P, t, lp, dr = C[n]
        s = 2 * np.pi * t / t[-1]
        k = np.sin(np.pi * t / t[-1]) if not lp else np.ones(P.F)          # a turn begins and ends on the spot
        b = SPOT + xf.unit([.055, 1, .02]) * REACH
        hold(P, b + np.stack([.02 * k, (.10 + .014 * np.cos(2 * s) * lp) * k, .02 * k], -1), np.stack([.055 + 0 * t, 1 + 0 * t, .02 + .10 * k + .02 * np.sin(s) * lp * k], -1))
    # ---- in a hurry, in the air, down: carried
    for n, a in dict(run=(66, 4), sprint=(76, 4), jump=(30, 0), double_jump=(34, 0), fall=(38, -12), slide=(84, -10), glide=(70, 0), flap=(70, 0), land=(34, -10), land_hard=(66, -22), roll=(88, 0), dash=(80, 0), hit=(20, -14), victory=(6, 0), dead=(89.4, -12)).items():
        if n in C:
            lance(C[n][0], *a)
    P, t = C["windup"][:2]
    lance(P, 14 - 46 * sm(.2, .62, t))
    P, t = C["strike"][:2]
    lance(P, -32 + 124 * sm(.03, .18, t))
    P, t = C["downed"][:2]
    sink = st.get("sink", (.0227, .0258))                 # clips.settle lifts the kneeling body by so much afterwards
    plant(P, (-.44, -sink[0], .50), (.10, 1, -.22))
    P, t = C["revive"][:2]
    plant(P, (-.58, -sink[1], .30), (.42, 1, -.12))
    P, t = C["sit"][:2]
    plant(P, (-.40, 0, .56), (.06, 1, -.26))

    U = dict(B, **{"head.stab": .8, "gaze.pitch": 3, "gaze.yaw": 0, "gaze.roll": 0, "head.yaw": 0, "neck.yaw": 0, "head.roll": 0})
    stand = {"h.x": 0, "h.y": B["h.y"], "h.z": 0, "h.pitch": 0, "h.yaw": 0, "h.roll": 0, "fL.z": 0, "fR.z": 0, "aL.swing": B["aB.swing"], "aL.abd": B["aB.abd"], "aL.elbow": B["aB.elbow"], "gaze.pitch": 3, "gaze.yaw": 0, "gaze.roll": 0, "aL.shup": 0, "neck.pitch": 0,
             **twist(0, 2)}
    lo = at("l", (.50, -.60, .28), xf.unit([0, .4, .9]), xf.unit([0, -.9, .4]), w=0)

    # ---- lean: both hands one above the other on the staff, his weight behind them. One leg rests
    front = np.array([-.015, 0, .50])
    two = dict(at("l", h=(0, 1, 0), e=(-.9, .15, -.4), o=(.012, .115, -.012), w=1, on=1, auto=.55), **{"aL.pout": .9, "aL.pdown": .8, "aL.pback": 0, "fing_l.curl": 1})
    ln = {"h.x": -.055, "h.y": -.035, "h.z": -.055, "h.pitch": 9, "h.roll": -4, "h.yaw": -5, "fL.z": .10, "fL.x": .11, "fR.z": -.05, "fL.yaw": 26, "aB.shup": 9, "aB.shfwd": 13, "gaze.pitch": 5, "gaze.yaw": 2, **twist(4, 11, 3)}
    P, t, lp = keyed(4.0, [
        (0, ln), (1.0, dict(twist(5, 8, 3), **{"aB.shup": 13, "h.y": -.030, "gaze.pitch": 3})), (1.9, dict(twist(2, 12, 3), **{"aB.shup": 9, "h.y": -.037, "h.x": -.045, "gaze.yaw": -9, "gaze.pitch": 7, "gaze.roll": 3})),
        (2.9, dict(twist(4, 8.5, 2), **{"aB.shup": 12.5, "h.y": -.031, "gaze.yaw": -6, "gaze.pitch": 4})), (4.0, ln)], dict(U, **two), True, 1.6)
    s = 2 * np.pi * t / 4.0
    q = {k: v.copy() for k, v in P.items() if k.endswith((".shup", ".shfwd"))}
    plant(P, front, np.stack([.012 * np.sin(s), np.ones(P.F), -.10 + .008 * np.sin(2 * s)], -1))
    P.update(q)
    P.update({"arm_r.pout": np.full(P.F, 1.1), "arm_r.pdown": np.full(P.F, .8), "arm_r.pback": np.zeros(P.F)})
    add("lean", (P, t, lp))
    # talk_b, the others' folded arms: he stands like that and talks with his head and one lifted hand
    up_ = at("l", (.10, .34, .72), xf.unit([.35, .85, -.2]), xf.unit([-.1, .9, .45]))
    P, t, lp = keyed(3.6, [
        (0, dict(ln, **{"grip_l.on": 1, "fing_l.curl": 1})), (.5, {"gaze.pitch": 0, "gaze.roll": -4, "grip_l.on": 1, "fing_l.curl": 1}), (1.0, dict(up_, **{"grip_l.on": 1, "gaze.pitch": 8, "gaze.roll": 2})),
        (1.45, dict(up_, **{"grip_l.on": 0, "fing_l.curl": .25, "gaze.pitch": 0, "gaze.yaw": 6, "gaze.roll": 3, "h.y": -.028, **twist(9, 6, 2)})), (1.80, dict(at("l", (.16, .22, .80)), **{"grip_l.on": 0, "gaze.pitch": 9})), (2.15, dict(up_, **{"grip_l.on": 0, "fing_l.curl": .25, "gaze.pitch": 1, "gaze.roll": -2})),
        (2.75, {"grip_l.on": 1, "fing_l.curl": 1, "gaze.yaw": -3, "gaze.pitch": 7}), (3.6, dict(ln, **{"grip_l.on": 1, "fing_l.curl": 1}))], dict(U, **two, **{"grip_l.x": .10, "grip_l.y": .34, "grip_l.z": .72}), True, 1.0)
    q = {k: v.copy() for k, v in P.items() if k.endswith((".shup", ".shfwd"))}
    plant(P, front, (0, 1, -.10))
    P.update(q)
    add("talk_b", (P, t, lp))

    # ---- point: he looks first, then the arm unrolls from the shoulder and stays there while he looks back to see whether they follow
    P, t, lp = keyed(1.2, [
        (0, dict(stand, **lo)),
        (.17, dict(twist(-9, -1), **{"grip_l.w": .25, "gaze.yaw": 12, "gaze.pitch": -3, "h.x": -.03, "h.y": B["h.y"] - .012, "h.yaw": -5})),
        (.30, dict(at("l", (.36, .20, .52), xf.unit([.1, .9, .3]), xf.unit([.2, .35, .9])), **twist(6, -2), **{"grip_l.w": 1, "gaze.yaw": 18, "fL.z": .05, "aL.shup": 6})),
        (13 * F_, dict(at("l", (.44, .50, 1.03), xf.unit([-.15, .98, -.2]), xf.unit([.24, .22, .95])), **twist(17, 3), **{"h.x": .045, "h.z": .055, "h.y": -.045, "h.yaw": 7, "fL.z": .16, "gaze.yaw": 16, "gaze.pitch": -5, "aL.shup": 9, "aL.shfwd": 14, "fR.pitch": -10})),
        (.52, dict(at("l", (.43, .475, 1.01)), **twist(16, 2), **{"grip_l.w": 1})),
        (.72, dict(at("l", (.435, .485, 1.015)), **twist(16, 2), **{"grip_l.w": 1, "gaze.yaw": -6, "gaze.pitch": 2, "gaze.roll": -4, "h.x": .04, "h.z": .05})),
        (.86, dict(at("l", (.43, .47, 1.0)), **twist(15, 3), **{"grip_l.w": 1, "gaze.yaw": 12, "gaze.pitch": -3, "gaze.roll": 0, "fL.z": .16, "h.yaw": 6, "fR.pitch": -10})),
        (1.04, dict(at("l", (.46, -.10, .62), xf.unit([0, .6, .8]), xf.unit([.1, -.5, .8])), **twist(5, 4), **{"grip_l.w": .7, "h.x": .01, "h.z": .015, "fL.z": .05, "aL.shup": 2, "aL.shfwd": 4, "fR.pitch": -3})),
        (1.2, dict(stand, **lo))], dict(U, **{"grip_l.auto": .5, "fing_l.curl": .18, "arm_l.pout": .7, "arm_l.pdown": 1.0, "arm_l.pback": 0}), lag=.5)
    plant(P, up=np.stack([.055 + .03 * sm(.15, .45, t) * (1 - sm(.85, 1.15, t)), np.ones(P.F), .02 + .02 * sm(.15, .45, t) * (1 - sm(.85, 1.15, t))], -1))
    add("point", (P, t, lp))

    # ---- lift_lamp: down a little to take the weight, then the staff goes up at the end of a long arm and the light with it
    P, t, lp = keyed(1.4, [
        (0, dict(stand, **{"h.y": B["h.y"]})),
        (.16, dict(twist(6, 9), **{"h.y": -.075, "h.pitch": 6, "h.x": -.02, "gaze.pitch": 10, "aL.swing": 6, "aL.elbow": 30})),
        (.34, dict(twist(-6, 0), **{"h.y": -.03, "h.pitch": 1, "fL.z": .13, "aL.swing": 22, "aL.abd": 26, "gaze.pitch": -2})),
        (16 * F_, dict(twist(-16, -7, -4), **{"h.y": .002, "h.x": -.035, "h.z": .055, "h.yaw": -6, "fL.z": .15, "fL.x": .10, "fR.pitch": -8, "aL.swing": 30, "aL.abd": 34, "aL.elbow": 36, "gaze.pitch": -11, "gaze.yaw": -5})),
        (.72, dict(twist(-15, -6, -4), **{"h.y": -.006, "aL.swing": 26, "aL.abd": 32, "gaze.pitch": -6, "gaze.yaw": 8})),
        (.98, dict(twist(-14, -6, -4), **{"h.y": -.003, "h.x": -.035, "h.z": .055, "fL.z": .15, "gaze.pitch": -7, "gaze.yaw": -10, "aL.abd": 30, "h.yaw": -6, "fR.pitch": -8})),
        (1.16, dict(twist(-4, 4), **{"h.y": -.045, "h.pitch": 4, "h.z": .025, "fL.z": .10, "aL.swing": 8, "gaze.pitch": 6, "gaze.yaw": 0})),
        (1.27, dict(twist(0, 5), **{"h.y": -.055, "h.pitch": 4, "h.x": -.01, "h.z": .005, "fL.z": .03, "fR.pitch": 0})),
        (1.4, stand)], dict(U, **{"aL.hflex": 6}), lag=.8)
    b0, u0 = SPOT + xf.unit([.055, 1, .02]) * REACH, np.array([.055, 1, .02])
    k = sm(.18, 16 * F_, t) * (1 - sm(.98, 38 * F_, t))
    k = k + .03 * np.sin(np.pi * np.clip((t - .5) / .3, 0, 1))                             # a little too far, then settled
    dip = np.zeros(P.F)
    top = np.array([-.30, rig.J["head"][1] + .115, .34])
    hand = b0 + (top - b0) * k[:, None] + np.stack([-.06 * np.sin(np.pi * np.clip(k, 0, 1)), dip, .10 * np.sin(np.pi * np.clip(k, 0, 1))], -1)
    hold(P, hand, u0 + (np.array([-.03, 1, .17]) - u0) * k[:, None] + np.stack([.02 * np.sin(5.2 * t) * k, 0 * t, 0 * t], -1))
    P["arm_r.shup"], P["arm_r.pback"] = 2 + 14 * k, .4 - .4 * k
    add("lift_lamp", (P, t, lp))

    # ---- laugh: it takes him from below, throws the head back, shakes the shoulders four times and lets go slowly
    belly = at("l", (.085, -.40, .44), xf.unit([-.25, .75, .55]), xf.unit([-.95, -.10, .10]))
    ha = lambda i: (.36 + .20 * i, .46 + .20 * i)
    keys = [(0, dict(stand, **lo, **{"head.pitch": 0})),
            (.14, dict(twist(0, 7), **{"grip_l.w": .4, "h.y": B["h.y"] - .02, "gaze.pitch": 8, "head.pitch": 3, "aL.shup": 3})),
            (.28, dict(belly, **twist(0, -7), **{"grip_l.w": 1, "h.y": B["h.y"] + .004, "h.z": -.035, "h.pitch": -4, "head.pitch": -21, "neck.pitch": -7, "aL.shup": 9}))]
    for i in range(4):
        a, b = ha(i)
        f = (1, .9, .7, .42)[i]
        keys += [(a, dict(belly, **twist(1.5 * (-1) ** i, -7 * f + 7 * f), **{"grip_l.w": 1, "aL.shup": 2, "head.pitch": -21 * f + 4 * f, "h.y": B["h.y"] - .022 * f})),
                 (b, dict(twist(0, -7 * f), **{"aL.shup": 10 * f, "head.pitch": -22 * f, "h.y": B["h.y"] + .004 * f}))]
    keys += [(1.12, dict(belly, **{"grip_l.w": 1, "neck.pitch": -3, "h.z": -.015})), (1.24, dict(twist(0, 5), **{"grip_l.w": .55, "head.pitch": 6, "h.pitch": 1, "head.yaw": 4})), (1.5, dict(stand, **lo, **{"head.pitch": 0, "head.yaw": 0}))]
    P, t, lp = keyed(1.5, keys, dict(U, **{"head.stab": 0, "grip_l.auto": .35, "fing_l.curl": .3, "arm_l.pout": 1.1, "arm_l.pdown": .5, "arm_l.pback": .3, "grip_l.cx": -.02, "grip_l.cy": 0, "grip_l.cz": .03}), lag=.4)
    e = sm(.2, .35, t) * (1 - sm(1.0, 1.3, t))
    plant(P, up=np.stack([.055 + .010 * np.sin(2 * np.pi * (t - .36) / .2) * e, np.ones(P.F), .02 - .03 * e], -1))
    P["arm_r.shup"] = 2 + .8 * (P.g("arm_l.shup"))
    add("laugh", (P, t, lp))

    # ---- sit_fire: bent towards the warmth, one palm held out to it, the staff laid against his shoulder
    P0, t, lp, dr = C["sit"]
    P = type(P0)(P0.F)
    P.update({k: v.copy() for k, v in P0.items()})
    s = 2 * np.pi * t / t[-1]
    P["spine.pitch"] = P["spine.pitch"] + 4
    P["chest.pitch"] = P["chest.pitch"] + 4
    P["head.yaw"], P["head.roll"] = 7 * np.sin(s), 2 * np.sin(s + 1)
    P["head.pitch"] = P["head.pitch"] + 3 + 2 * np.sin(s + .6)
    kz = P["foot_l.z"][0] * L
    g = np.stack([.13 + .012 * np.sin(s), .69 + .016 * np.sin(2 * s + .5), kz + .13 + .02 * np.sin(s + 1.2)], -1)
    for i, a in enumerate("xyz"):
        P["grip_l." + a] = g[:, i]
    for k_, v in dict(w=1, world=1, auto=.4, on=0, hx=-.55, hy=.80, hz=.10, ex=.05, ey=.50, ez=.86).items():
        P["grip_l." + k_] = np.full(P.F, float(v))
    P["grip_l.hx"] = -.55 + .10 * np.sin(s)
    P["fing_l.curl"] = .16 + .06 * np.sin(2 * s)
    P["arm_l.pout"], P["arm_l.pdown"], P["arm_l.pback"] = np.full(P.F, .5), np.full(P.F, 1.0), np.zeros(P.F)
    plant(P, (-.33, 0, .66), (-.015, 1, -.60))
    add("sit_fire", (P, t, lp), False)
