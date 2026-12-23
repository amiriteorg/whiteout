"""Hands that work a weapon: the bolt of the long rifle, four rounds pressed into it, the charge of the gust launcher. The weapon's own clips say where its
parts are (gear.rf_*, gear.gl_*); here a hand goes there, holds on for as long as the part moves, and lets go. Everything is measured in the axes of the
weapon, which both hands and the shoulder carry: the hand that is busy is not the one it hangs from.

All three clips begin and end in the first frame of aim_idle."""
import numpy as np
from . import xf, gear as W
from .pose import SEAT, Curves, evaluate

SHOTS = {"rifle_cycle": W.RF_T, "rifle_reload": W.RF_RT, "launcher_reload": W.GL_T}
RIGHT, LEFT = SEAT, SEAT * [-1, 1, 1]
KNOB = np.array([.016, 0, .012])                 # what of the right hand is on the knob: the crook of the closed fingers
PINCH = np.array([.020, .004, .030])             # on the rounds: the tips
HOOK, FLAT = np.array([-.018, 0, .018]), np.array([-.006, 0, .004])      # of the left on the charge: the crook, and the palm that slaps it
# from when to when a hand is on a part; check.py holds the clips to it
ON = {"rifle_cycle": {"knob": (.24, .68)}, "rifle_reload": {"knob": (.18, .40), "rounds": (W.RF_TAKE, W.RF_PRESS[1]), "knob_2": (1.30, 1.52)},
      "launcher_reload": {"spent": (W.GL_GRAB, W.GL_OFF), "charge": (W.GL_TAKE, W.GL_IN), "slap": (W.GL_SLAP, W.GL_SLAP + .03)}}
EVENTS = {"rifle_cycle": {"kick": 1 / 30.0, "up": .24, "back": .30, "eject": W.RF_EJECT, "forward": .47, "shut": .68},
          "rifle_reload": {"open": .40, "take": W.RF_TAKE, "press": W.RF_PRESS[0], "in": W.RF_PRESS[1], "shut": 1.52},
          "launcher_reload": {"out": W.GL_OUT, "throw": W.GL_OFF, "take": W.GL_TAKE, "in": W.GL_IN, "lock": W.GL_SLAP}}


def work(P, k, t, phases):
    """phases: [(from, to, {o, h, e, c, curl, auto}, arc)]: where hand k is while it is on something, each a constant or one value a frame. Between two it
    travels, bowed out by the later one's arc."""
    names = dict(o=3, h=3, e=3, c=3, curl=0, auto=0)
    out = {}
    for n, dim in names.items():
        full = lambda v: np.broadcast_to(np.asarray(v, float), (len(t), dim) if dim else (len(t),))
        q = np.array(full(phases[0][2][n]))
        for (_, b, _, _), (a, _, d, arc) in zip(phases[:-1], phases[1:]):
            u = xf.sm(b, a, t)
            v = full(d[n])
            q = q * (1 - u[:, None]) + v * u[:, None] if dim else q * (1 - u) + v * u
            if n == "o":
                q = q + np.sin(np.pi * u)[:, None] * np.asarray(arc, float)
        out[n] = q
    g = "grip_%s." % k
    for n in "ohec":
        for i, a in enumerate("xyz"):
            P[g + n + a] = out[n][:, i]
    P["fing_%s.curl" % k], P[g + "auto"], P[g + "gun"] = out["curl"], out["auto"], np.ones(len(t))


def guns(rig, st, aim, add, keyed):
    """aim: the curves of aim_idle."""
    a0 = {k: float(v[0]) for k, v in aim.items()}
    two = Curves(2, a0)
    _, _, rep, G, X = evaluate(rig, two)
    Gg = xf.ypr(a0["gun.yaw"], -a0["gun.pitch"], a0["gun.roll"])
    gp = X["hand_r"][0] + G["hand_r"][0] @ (rig.J["hand_socket_r"] - rig.J["hand_r"])        # where the weapon really is: a short arm does not get to where it aims for
    a0.update(zip(("gun.x", "gun.y", "gun.z"), (gp - X["chest"][0]) / rig.arm))
    # the left hand holds the fore stock where it got to when taking aim, and does not slide along it from there
    f = Gg.T @ (X["hand_l"][0] + G["hand_l"][0] @ rig.A["l"] @ np.array([-.03, -.055, 0]) - gp)
    a0.update({"gun.fx": f[0], "gun.fy": f[1], "gun.fz": f[2]})
    ab = dict(a0)
    G_ = lambda x=0, y=0, z=0, pitch=0, yaw=0, roll=0: {"gun.x": a0["gun.x"] + x, "gun.y": a0["gun.y"] + y, "gun.z": a0["gun.z"] + z, "gun.pitch": a0["gun.pitch"] + pitch, "gun.yaw": a0["gun.yaw"] + yaw, "gun.roll": a0["gun.roll"] + roll}
    more = lambda **k: {n.replace("__", "."): a0.get(n.replace("__", "."), 0.0) + d for n, d in k.items()}
    still = dict(G_(), **more(chest__pitch=0, spine__pitch=0, chest__yaw=0, gaze__pitch=0, gaze__yaw=0, arm_r__shfwd=0, arm_r__shup=0, hips__z=0, neck__pitch=0))
    unit = lambda *a: xf.unit(np.array(a, float))
    grip = dict(o=RIGHT, c=RIGHT, h=(0, 1, 0), e=(0, 0, 1), curl=1, auto=0)

    def knob(t, clip):
        """The fist round the handle: it rolls palm up as the bolt turns up, and palm down as it is turned shut."""
        lift, _ = W.rf_bolt(t, clip)
        u = (lift / W.RF_LIFT)[:, None]
        return dict(o=W.rf_knob(t, clip), c=KNOB, h=xf.unit(unit(.45, .88, -.10) * (1 - u) + unit(-.30, .94, -.14) * u), e=xf.unit(unit(.34, .05, .94) * (1 - u) + unit(.30, .12, .94) * u), curl=.82, auto=.2)

    # ---- the shot's kick, and then the bolt: up, back with the case flying, home, down
    P, t, lp = keyed(W.RF_T, [
        (0, still),
        (1 / 30.0, dict(G_(z=-.24, y=.06, pitch=9, roll=-3), **more(chest__pitch=-8, chest__yaw=-6, gaze__pitch=-4, arm_r__shfwd=-11, hips__z=-.035))),
        (.10, dict(G_(z=-.10, y=.03, pitch=3.5), **more(chest__pitch=-3, chest__yaw=-2, gaze__pitch=-1, arm_r__shfwd=-5, hips__z=-.01))),
        (.18, dict(G_(z=-.03, y=.0, pitch=2.5, roll=-3), **more(chest__pitch=-1, chest__yaw=0, gaze__pitch=0, arm_r__shfwd=0, hips__z=0))),
        (.30, dict(G_(z=-.02, y=-.02, x=.02, pitch=5, roll=-9), **more(chest__yaw=0, arm_r__shfwd=2, arm_r__shup=3))),
        (.42, dict(G_(z=-.06, y=-.02, x=.02, pitch=7, roll=-10), **more(chest__yaw=-7, chest__pitch=-1, arm_r__shfwd=-10, arm_r__shup=5, neck__pitch=1))),
        (.47, dict(G_(z=-.055, y=-.02, x=.02, pitch=6.5, roll=-10), **more(chest__yaw=-6, arm_r__shfwd=-9))),
        (.60, dict(G_(z=.005, y=-.015, x=.015, pitch=2, roll=-8), **more(chest__yaw=2, chest__pitch=1, arm_r__shfwd=4, arm_r__shup=2, neck__pitch=0))),
        (.68, dict(G_(z=0, y=-.012, x=.005, pitch=1, roll=-3), **more(chest__yaw=1, chest__pitch=0, arm_r__shfwd=1))),
        (W.RF_T, still)], ab, lag=.15)
    on = ON["rifle_cycle"]["knob"]
    work(P, "r", t, [(0, .13, grip, 0), (on[0] - .012, on[1], knob(t, "cycle"), (-.030, .010, 0)), (.785, 1, grip, (-.022, .008, 0))])
    P["grip_r.w"] = xf.sm(0, .07, t) * (1 - xf.sm(.75, .8, t))
    b = xf.sm(.16, .40, t) * (1 - xf.sm(.60, .78, t))
    for n, to in (("pout", 1.25), ("pdown", .55), ("pback", .55)):       # the elbow goes out as the bolt comes back
        P["arm_r." + n] = P.g("arm_r." + n, {"pout": .55, "pdown": 1.0, "pback": .35}[n]) * (1 - b) + to * b
    add("rifle_cycle", (P, t, lp))

    # ---- four rounds: the bolt is opened and stays open, the hand goes to the belt, presses them in from above, and shuts it
    # who can hardly reach the grip when aiming (Boden: short arms, a wide chest) brings the rifle in to where the hand gets to the belt
    near = max(0.0, rep["reach_r"] - .90)
    low = lambda x=0, y=0, z=0, p=0, yw=0, r=0: G_(x=.10 - 1.5 * near + x, y=-.20 + near + y, z=-.12 - 1.5 * near + z, pitch=17 + p, yaw=12 + yw, roll=-20 + r)
    look = lambda p, y, **k: more(gaze__pitch=p, gaze__yaw=y, **k)
    P, t, lp = keyed(W.RF_RT, [
        (0, still),
        (.17, dict(low(z=.03, y=.05, p=-5, r=6), **look(12, -2, chest__pitch=2, chest__yaw=2))),
        (.27, dict(low(), **look(20, -3, chest__pitch=4, chest__yaw=0, arm_r__shfwd=2, arm_r__shup=2, neck__pitch=4))),
        (.40, dict(low(z=-.04, p=2), **look(21, -3, chest__pitch=4, chest__yaw=-7, arm_r__shfwd=-9, arm_r__shup=4))),
        (.62, dict(low(y=.01), **look(25, -12, chest__pitch=5, chest__yaw=-6, arm_r__shfwd=-6, arm_r__shup=-2, neck__pitch=6))),
        (.70, dict(low(y=.012, r=-2), **look(25, -12, chest__pitch=5, chest__yaw=-4, arm_r__shfwd=-4, arm_r__shup=-2))),
        (.96, dict(low(y=.008, r=-4), **look(22, -3, chest__pitch=4, chest__yaw=2, arm_r__shfwd=6, arm_r__shup=6))),
        (1.06, dict(low(y=.010, r=-4), **look(22, -2, chest__pitch=4, arm_r__shup=6))),
        (1.20, dict(low(y=-.035, r=-4, p=-2), **look(22, -2, chest__pitch=7, chest__yaw=3, arm_r__shfwd=7, arm_r__shup=0))),
        (1.31, dict(low(y=.0, z=-.03, r=0), **look(20, -2, chest__pitch=4, chest__yaw=-3, arm_r__shfwd=-6, arm_r__shup=3, neck__pitch=4))),
        (1.44, dict(low(y=.06, z=.05, p=-7, r=8), **look(12, -1, chest__pitch=3, chest__yaw=2, arm_r__shfwd=3, arm_r__shup=2))),
        (1.54, dict(G_(x=.02, y=-.05, z=-.02, pitch=4, yaw=3, roll=-5), **look(4, 0, chest__pitch=1, chest__yaw=0, arm_r__shfwd=0, neck__pitch=1))),
        (W.RF_RT, still)], ab, lag=.25)
    on = ON["rifle_reload"]
    p, tilt = W.rf_rounds(t)
    R = xf.rx(tilt)
    o = p + xf.mv(R, np.array([-.010, .012, -.004]))
    o[:, 1] = np.where(t > .9, np.maximum(o[:, 1], .080), o[:, 1])          # the thumb stops at the mouth of the port
    rounds = dict(o=o, c=PINCH, h=xf.mv(R, unit(.42, .90, -.12)), e=xf.mv(R, unit(.42, -.30, .86)), curl=.45, auto=.15)
    k_ = knob(t, "reload")
    work(P, "r", t, [(0, .08, grip, 0), (on["knob"][0] - .012, on["knob"][1], k_, (-.030, .010, 0)), (on["rounds"][0] - .03, on["rounds"][1], rounds, (-.05, 0, 0)), (on["knob_2"][0] - .012, on["knob_2"][1], k_, (-.05, .02, 0)),
                     (1.635, 2, grip, (-.022, .008, 0))])
    P["grip_r.w"] = xf.sm(0, .07, t) * (1 - xf.sm(1.60, W.RF_RT, t))
    b = xf.sm(.10, .34, t) * (1 - xf.sm(1.46, 1.63, t))
    for n, to in (("pout", 1.25), ("pdown", .60), ("pback", .70)):
        P["arm_r." + n] = P.g("arm_r." + n, {"pout": .55, "pdown": 1.0, "pback": .35}[n]) * (1 - b) + to * b
    add("rifle_reload", (P, t, lp))

    # ---- the launcher: the left hand draws the burnt-out charge from its side, throws it off, brings another from the belt, pushes it home and slaps it
    tip = lambda x=0, y=0, z=0, p=0, yw=0, r=0: G_(x=.10 + x, y=-.17 + y, z=-.17 + z, pitch=20 + p, yaw=6 + yw, roll=24 + r)
    P, t, lp = keyed(W.GL_T, [
        (0, still),
        (.15, dict(tip(), **look(17, 4, chest__pitch=3, chest__yaw=0))),
        (W.GL_OUT, dict(tip(x=-.03, r=5), **look(20, 6, chest__pitch=3, chest__yaw=6))),
        (W.GL_OFF, dict(tip(x=-.02, r=3), **look(20, 10, chest__pitch=2, chest__yaw=9))),
        (W.GL_TAKE, dict(tip(y=.01), **look(22, 12, chest__pitch=5, chest__yaw=5))),
        (.71, dict(tip(y=.015, r=3), **look(20, 5, chest__pitch=4, chest__yaw=0))),
        (W.GL_IN, dict(tip(x=-.02, y=.01, r=2), **look(19, 4, chest__pitch=4, chest__yaw=-4))),
        (W.GL_SLAP - .035, dict(tip(x=.0, y=.02, r=4), **look(18, 4, chest__pitch=3, chest__yaw=1))),
        (W.GL_SLAP + .005, dict(tip(x=-.05, y=.03, r=-4, p=-4), **look(15, 2, chest__pitch=3, chest__yaw=-6))),
        (1.0, dict(G_(x=.03, y=-.05, z=-.05, pitch=7, yaw=2, roll=7), **look(6, 1, chest__pitch=1, chest__yaw=-1))),
        (W.GL_T, still)], ab, lag=.25)
    end = W.GL_C + [.043, 0, 0]
    hook = dict(h=unit(.05, .50, -.86), e=unit(-.10, .86, .50), c=HOOK, curl=.55, auto=.2)
    slap = np.stack([.043 + .055 * xf.sm(W.GL_IN, W.GL_SLAP - .04, t) * (1 - xf.sm(W.GL_SLAP - .034, W.GL_SLAP, t)), 0 * t, 0 * t], -1) + W.GL_C
    on = ON["launcher_reload"]
    work(P, "l", t, [
        (0, on["spent"][1], dict(hook, o=end + W.gl_spent(np.minimum(t, W.GL_OFF))), 0),
        (on["charge"][0] - .03, on["charge"][1], dict(hook, o=end + W.gl_fresh(t)), (.03, 0, 0)),
        (W.GL_SLAP - .04, 2, dict(o=slap, h=unit(.0, .72, -.69), e=unit(0, .69, .72), c=FLAT, curl=.12, auto=.1), 0)])
    P["grip_l.w"] = xf.sm(.01, W.GL_GRAB - .01, t) * (1 - xf.sm(W.GL_SLAP + .035, 1.08, t))
    add("launcher_reload", (P, t, lp))
