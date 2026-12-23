"""What the adventure asks of the whole body: the slam, a call, setting something down, climbing a ledge, a stagger, forcing a lid; and the four ways to
steer the glider. LEDGE and LID give the game the heights and the path these were made for."""
import numpy as np
from . import xf
from .combat import at, twist, F_
from .pose import SEAT, evaluate

SHOTS = {"slam": .7, "call": .9, "plant": .6, "mantle": .5, "stagger": .6, "open": 1.0, "plunge": 2.0, "plunge_land": .7}
LOOPS = {"glide_l": 2.4, "glide_r": 2.4, "glide_dive": 1.6, "glide_flare": 2.4}
EVENTS = {"slam": {"leave": 5 * F_, "strike": .4}, "call": {"voice": 11 * F_}, "plant": {"place": .3}, "mantle": {"hands_off": 10 * F_}, "open": {"give": .6, "let_go": .7, "up": .84}, "plunge": {"up": .16}, "plunge_land": {"strike": 3 * F_}}
BREEZE_Y = .15                 # as in clips.BREEZE
LEDGE = (1.6, .36)            # metres: height of the ledge, and how far its edge is in front of the root when the clip starts
LID = dict(front=.36, rim=.36, depth=.56)     # chest: its front face this far ahead of the root, the rim this high
# what the game has to move along with a clip: a smoothstep from the first second to the last
PATHS = {"mantle": {"root": {"up": [1.6, .04, .35], "forward": [.56, .20, .47], "ledge_ahead": .36}},
         # where the friend kneels for the hands to lie on them, from the root of who helps: metres to the left and ahead, and turned to the left by yaw. Made for `downed`
         "revive": {"patient": {"at": [-.20, .74], "yaw": 90, "shoulder": [.055, .820, .615], "chest": [.135, .610, .665]}},
         "open": {"lid": {"degrees": 62.0, "gives": [.06, .30, .58], "flies": [.94, .58, .84], "chest_ahead": .64}}}
LET_GO = .70                  # the hands leave the lid here, it flies on by itself


def root_path(t):
    """Where the game moves the root during `mantle`: up first, then in over the edge. Returns y, z in metres."""
    (u, u0, u1), (f, f0, f1) = (PATHS["mantle"]["root"][k] for k in ("up", "forward"))
    return u * xf.sm(u0, u1, t), f * xf.sm(f0, f1, t)


def lid(t):
    """Angle of the chest's lid in degrees while `open` lifts it."""
    p = PATHS["open"]["lid"]
    return p["degrees"] * sum(a * xf.sm(b, c, t) for a, b, c in (p["gives"], p["flies"]))


def tend(rig, st, rv, B, add, keyed):
    """revive: down on one knee beside a friend who kneels (PATHS["revive"]), the right hand on the near shoulder, the left under the chest, holding them up as they
    breathe. rv: the kneeling pose."""
    short = float(np.clip((.50 - rig.arm) / .18, 0, 1)) ** 2     # short arms: closer, with the whole trunk
    p = dict(rv, **{"h.pitch": 20 + 16 * short, "h.z": -.02 + .32 * short, "spine.pitch": 13 + 5 * short, "chest.pitch": 9 + 5 * short, "head.pitch": 2, "gaze.pitch": 20, "aB.ik": 0, "aB.shfwd": 8 + 10 * short, "aB.shup": 2})
    top, front = (np.array(PATHS["revive"]["patient"][k]) - [0, .013, 0] for k in ("shoulder", "chest"))      # clips.settle lifts them all by about as much, off the snow
    top = top - [0, .10 * short, 0]                              # Kira gets no higher than the upper arm
    hands = lambda dy=0.0, dx=0.0: dict(at("r", top + [dx, dy, 0], xf.unit([.98, .05, -.15]), xf.unit([.15, -.22, .96])), **at("l", front + [0, dy, 0], xf.unit([.60, .78, -.10]), xf.unit([-.06, .10, .99])))
    add("revive", keyed(1.2, [
        (0, dict(p, **hands())),
        (.3, dict(hands(-.010, .012), **{"chest.pitch": p["chest.pitch"] + 2, "h.y": rv["h.y"] - .008, "aB.shup": -1})),
        (.6, dict(hands(.004), **{"chest.pitch": p["chest.pitch"] - 1, "h.y": rv["h.y"], "head.pitch": 5, "aB.shup": 4})),
        (.9, dict(hands(-.008, -.012), **{"chest.pitch": p["chest.pitch"] + 1, "h.y": rv["h.y"] - .006, "aB.shup": 0})),
        (1.2, dict(p, **hands()))],
        dict(B, **{"head.stab": .6, "grip_l.w": 1, "grip_r.w": 1, "grip_l.world": 1, "grip_r.world": 1, "grip_l.auto": .25, "grip_r.auto": .25, "fing_l.curl": .15, "fing_r.curl": .30, "grip_r.cx": .020, "grip_l.cx": -.020, "grip_l.cy": 0, "grip_r.cy": 0,
                   "grip_l.cz": .010, "grip_r.cz": .010, "arm_l.pout": .9, "arm_r.pout": 1.1, "arm_l.pdown": 1.0, "arm_r.pdown": .6, "arm_l.pback": .2, "arm_r.pback": .1}), True, .6))


def moves(rig, st, B, air, add, keyed):
    A, L, d = rig.arm, rig.L, rig.d
    wide = float(np.clip((rig.J["upper_arm_l"][0] - .18) / .09, 0, 1.1))      # a man as broad as a door: bigger boots over the ledge, shoulders further from what he lifts
    hh = lambda m: (m - rig.J["hips"][1]) / L                    # hips at a height in metres
    U = dict(B, **{"head.stab": .85, "gaze.pitch": 3, "cloth.calm": .9, "cloth.heavy": 1, "neck.yaw": 0, "head.yaw": 0})
    stand = {"h.x": 0, "h.y": B["h.y"], "h.z": 0, "h.pitch": 0, "h.yaw": 0, "h.roll": 0, "spine.pitch": 0, "chest.pitch": 0, "spine.yaw": 0, "chest.yaw": 0, "spine.roll": 0, "chest.roll": 0, "aB.swing": B["aB.swing"], "aB.abd": B["aB.abd"],
             "aB.elbow": B["aB.elbow"], "aB.shup": 0, "aB.shfwd": 0, "fB.y": 0, "fB.z": 0, "fL.x": B.get("fL.x", .05), "fR.x": B.get("fR.x", .05), "fB.pitch": 0, "fL.yaw": B["fL.yaw"], "fR.yaw": B["fR.yaw"], "gaze.pitch": 3, "gaze.yaw": 0}
    if "fB.x" in B:
        stand["fL.x"] = stand["fR.x"] = B["fB.x"]
    g0 = lambda w: {"grip_l.w": w, "grip_r.w": w}

    # ---- slam: a coil, a leap with the weapon over the head, and everything comes down on one spot in front
    R = lambda p, h, e=None, **k: at("r", p, h, e, **k)      # metres from the root: the ground is where it is, whoever strikes
    hit = (-.05, .29, .50 + .10 * L)
    rest_r = (-.30 - .10 * (A - .4), rig.J["hips"][1] - .03, .10)
    top = rig.J["head"][1]
    down = xf.unit([.0, -.42, .90])
    add("slam", keyed(.7, [
        (0, dict(stand, **R(rest_r, xf.unit([0, .35, .94])), **{"grip_r.w": 0, "gaze.pitch": 3})),
        (.10, dict(R((-.40 - .12 * wide, top - .42 - .10 * wide, -.06 + .10 * wide), xf.unit([-.1, .7, -.7])), **twist(-18, 14), **{"grip_r.w": 1, "h.y": -.24, "h.pitch": 18, "h.z": -.05, "aL.swing": 36, "aL.abd": 20, "aL.elbow": 40, "fB.pitch": 0, "gaze.pitch": 6})),
        (5 * F_, dict(R((-.36, top + .10, .02), xf.unit([-.05, .75, -.65])), **twist(-14, -8), **{"h.y": .02, "h.pitch": 4, "h.z": .02, "fB.pitch": -38, "fB.y": .0, "aL.swing": 74, "aL.abd": 26})),
        (.27, dict(R((-.20, top + .44, .10), xf.unit([.05, .15, -.98])), **twist(-10, -24), **{"h.y": .40, "h.pitch": -4, "h.z": .06, "fL.y": .54, "fL.z": .16, "fR.y": .46, "fR.z": -.30, "fL.pitch": -24, "fR.pitch": -52, "aL.swing": 118, "aL.abd": 30, "aL.elbow": 26,
                       "aR.shup": 18, "gaze.pitch": 16})),
        (.34, dict(R((-.12, .86 * top, .52), xf.unit([.02, .86, .50])), **twist(4, 12), **{"h.y": .12, "h.pitch": 16, "fL.y": .16, "fL.z": .34, "fR.y": .14, "fR.z": -.30, "fL.pitch": 8, "aL.swing": 60, "aL.abd": 44})),
        (.4, dict(R(hit, down), **twist(15, 46), **{"h.y": -.40, "h.pitch": 34, "h.z": .10, "fL.y": 0, "fL.z": .42, "fL.x": .10, "fR.y": 0, "fR.z": -.32, "fR.x": .10, "fL.pitch": 0, "fR.pitch": -40, "aL.swing": -30, "aL.abd": 52, "aL.elbow": 30, "aR.shup": -4,
                       "aR.shfwd": 16, "gaze.pitch": 26})),
        (.46, dict(R((hit[0], hit[1] - .015, hit[2] + .01), down), **twist(17, 52), **{"h.y": -.45, "h.pitch": 37, "aL.swing": -52, "aL.abd": 40, "gaze.pitch": 22})),
        (.54, dict(R((hit[0] - .02, hit[1] + .02, hit[2] - .02), xf.unit([0, -.20, .98])), **twist(12, 40), **{"h.y": -.38, "h.pitch": 30, "fL.z": .42, "fR.z": -.32, "fR.pitch": -36, "grip_r.w": 1, "fL.y": 0, "fR.y": 0})),
        (.63, dict(R((-.24, rig.J["hips"][1] - .10, .30), xf.unit([0, .3, .95])), **twist(3, 12), **{"h.y": -.12, "h.pitch": 10, "h.z": .03, "fL.y": .05, "fL.z": .20, "fR.y": .03, "fR.z": -.16, "fR.pitch": -18, "grip_r.w": .7})),
        (.7, dict(stand, **R(rest_r, xf.unit([0, .35, .94])), **{"grip_r.w": 0}))],
        dict(U, **{"grip_r.auto": .8, "arm_r.pout": .8, "arm_r.pdown": .8, "arm_r.pback": .3, "fing_r.curl": 1, "grip_r.world": 1}), lag=.2))

    # ---- plunge: a fall with the blade first. Both fists over the head, the back a drawn bow, knees up; held for as long as the ground takes. plunge_land begins
    # in that very pose a tenth of a second before the snow (the game sees it coming), so the edge and the feet arrive together
    two = dict(at("l", h=(0, 1, 0), e=(-.35, 0, .94), o=(SEAT[0], -.086, SEAT[2]), on=1, w=1, auto=.7), **{"fing_l.curl": 1})
    hi = lambda dx=0, dy=0, dz=0: R((-.045 + dx, top + .25 + .10 * wide + dy, .0 + dz), xf.unit([.03, .30, -.95]), xf.unit([.10, .90, .30]))
    ball_ = {"h.pitch": -4, "h.y": .06, "h.z": 0, "spine.yaw": 0, "chest.yaw": 0, "spine.roll": 0, "chest.roll": 0, "spine.pitch": -9, "chest.pitch": -13, "lL.ik": 0, "lR.ik": 0, "lL.swing": 96, "lL.knee": 116, "lL.ankle": -16, "lR.swing": 62, "lR.knee": 118, "lR.ankle": -30, "lB.abd": 8,
             "aB.shup": 24, "aB.shfwd": 8, "gaze.pitch": 26, "neck.pitch": 6}
    up2 = {"arm_l.pout": 1.1, "arm_l.pdown": .1, "arm_l.pback": -.6, "arm_r.pout": 1.1, "arm_r.pdown": .1, "arm_r.pback": -.6}
    dive = dict(hi(), **ball_, **up2)
    pb = dict(air, **two, **{"grip_r.w": 1, "grip_r.world": 1, "grip_r.auto": .5, "fing_r.curl": 1, "head.stab": .9, "cloth.calm": .5, "wind.y": 11, "wind.z": -4, "coat.lift": 12, "neck.yaw": 0, "head.yaw": 0})
    add("plunge", keyed(2.0, [
        (0, dict(R((-.20, rig.J["chest"][1] + .06, .30), xf.unit([.05, .95, -.25]), xf.unit([.1, .2, .95])), **dict(ball_, **{"spine.pitch": 14, "chest.pitch": 12, "lL.swing": 60, "lL.knee": 74, "lR.swing": 24, "lR.knee": 70, "aB.shup": 6}),
                 **{"arm_l.pout": .9, "arm_l.pdown": .9, "arm_l.pback": .2, "arm_r.pout": .9, "arm_r.pdown": .9, "arm_r.pback": .2})),
        (.09, dict(R((-.10, top + .14, .22), xf.unit([.04, .92, -.38]), xf.unit([.1, .4, .90])), **{"spine.pitch": 0, "chest.pitch": -2, "lL.swing": 88, "lL.knee": 100, "lR.swing": 50, "lR.knee": 104})),
        (.16, dict(dive, **hi(0, .03, -.05), **{"chest.pitch": -17, "spine.pitch": -11, "lL.swing": 102, "lR.swing": 68})),
        (.26, dive), (.55, dict(hi(.006, -.008, .010), **{"lL.swing": 93, "lR.swing": 66, "chest.pitch": -11, "h.roll": 1.5})), (.9, dict(hi(-.006, .006, -.006), **{"lL.swing": 98, "lR.swing": 60, "chest.pitch": -14, "h.roll": -1})),
        (1.3, dict(hi(.004, -.006, .008), **{"lL.swing": 94, "lR.swing": 65, "chest.pitch": -12, "h.roll": 1})), (1.65, dict(hi(-.004, .004, -.004), **{"lL.swing": 97, "lR.swing": 61, "h.roll": 0})), (2.0, dive)], pb, lag=.15))
    pit, low_ = (-.055, .315, .52 + .10 * L), xf.unit([.03, -.60, .80])
    add("plunge_land", keyed(.7, [
        (0, dict(dive, **{"wind.y": 11, "grip_r.w": 1})),
        (F_, dict(R((-.07, top + .16, .26), xf.unit([.03, .90, -.20]), xf.unit([.1, .3, .95])), **twist(0, 8), **{"h.pitch": 10, "h.y": .02, "lL.swing": 70, "lL.knee": 70, "lR.swing": 30, "lR.knee": 70, "aB.shup": 12})),
        (2 * F_, dict(R((-.06, .74 * top, .60), xf.unit([.02, .45, .90]), xf.unit([.05, -.5, .7])), **twist(0, 30), **{"h.pitch": 26, "h.y": -.16, "lB.ik": .7, "lL.swing": 44, "lL.knee": 40, "lR.swing": 6, "lR.knee": 44, "fL.y": .05, "fR.y": .06,
                                                                                                                                "aB.shup": 0, "arm_l.pdown": .8, "arm_r.pdown": .8, "arm_l.pback": .2, "arm_r.pback": .2})),
        (3 * F_, dict(R(pit, low_, xf.unit([.05, -.80, -.30])), **twist(4, 46), **{"h.pitch": 34, "h.y": -.42, "h.z": .08, "lB.ik": 1, "fL.y": 0, "fR.y": 0, "fL.z": .40, "fR.z": -.34, "fB.x": .12, "fL.pitch": 0, "fR.pitch": -42, "fR.yaw": 18, "aB.shup": -4,
                                                                                     "aB.shfwd": 18, "gaze.pitch": 24, "wind.y": 5})),
        (.16, dict(R((pit[0], pit[1] - .05, pit[2] - .01), low_), **twist(5, 55), **{"h.pitch": 40, "h.y": -.54, "fR.pitch": -50, "gaze.pitch": 20, "wind.y": 1})),
        (.27, dict(R((pit[0], pit[1] - .035, pit[2] - .01), low_), **twist(5, 51), **{"h.pitch": 38, "h.y": -.51, "gaze.pitch": 12, "grip_l.w": 1})),
        (.40, dict(R((pit[0] - .03, pit[1] + .05, pit[2] - .04), xf.unit([0, -.30, .95]), xf.unit([.05, -.85, .2])), **twist(0, 36), **{"h.pitch": 27, "h.y": -.34, "fR.pitch": -34, "fL.z": .40, "fR.z": -.34, "grip_l.w": 1, "h.z": .06})),
        (.55, dict(R((-.26, rig.J["hips"][1] - .02, .30), xf.unit([0, .4, .92]), xf.unit([0, -.6, .8])), **twist(-4, 11), **{"h.pitch": 10, "h.y": -.12, "fL.z": .18, "fL.y": .05, "fR.z": -.16, "fR.y": .03, "fR.pitch": -14, "grip_l.w": 0, "grip_r.w": .7, "aB.shfwd": 4})),
        (.7, dict({k: v for k, v in stand.items()}, **R(rest_r, xf.unit([0, .35, .94])), **{"grip_r.w": 0, "grip_l.w": 0, "wind.y": BREEZE_Y, "fR.yaw": B["fR.yaw"], "neck.pitch": 0}))],
        dict(pb, **{"coat.lift": 0, "wind.z": -1.0, "lB.ik": 0}), lag=.1))

    # ---- call: a breath, then the hollow hand beside the mouth and the whole chest behind it. The hand is set by the face, wherever the head goes
    my, mz = getattr(rig, "mouth", None) or (rig.J["head"][1] + .040, .125)
    m = np.array([.072, rig.J["head"][1] - rig.J["chest"][1] + .012, .150]) / A
    lm = lambda dy=0.0, dz=0.0: at("l", m + [0, dy, dz], xf.unit([-.20, .70, -.60]), xf.unit([-.15, .62, .77]))
    lo = lambda: at("l", (.52, -.55, .30), xf.unit([0, .4, .9]), xf.unit([0, -.9, .4]))
    r = keyed(.9, [
        (0, dict(stand, **lo(), **{"grip_l.w": 0, "head.pitch": -1, "fing_l.curl": .5})),
        (.22, dict(lm(-.12, .06), **twist(-7, -12), **{"grip_l.w": .8, "h.z": -.06, "h.y": B["h.y"] - .01, "aB.shup": 10, "h.pitch": -2, "head.pitch": -4, "aR.swing": -10, "fL.z": .02, "fL.y": .05, "fing_l.curl": .30})),
        (.33, dict(lm(), **{"grip_l.w": 1, "fL.z": .22, "fL.y": 0, "h.z": .03})),
        (11 * F_, dict(lm(.01, .02), **twist(8, 9), **{"h.z": .10, "h.y": -.055, "h.pitch": 5, "head.pitch": -13, "aB.shup": 3, "aR.swing": -26, "aR.abd": 20, "aR.elbow": 34, "fR.pitch": -10})),
        (.55, dict(lm(.01, .02), **twist(9, 11), **{"h.z": .11, "h.y": -.06, "head.pitch": -14, "aR.swing": -28})),
        (.66, dict(lm(-.01, .01), **twist(7, 7), **{"grip_l.w": 1, "head.pitch": -9, "h.z": .09, "fL.z": .22, "fR.pitch": -8, "fL.y": 0, "fing_l.curl": .30})),
        (.80, {"grip_l.w": .25, "fL.y": .04, "fL.z": .08, "head.pitch": -3, "h.z": .02, "fR.pitch": 0}),
        (.9, dict(stand, **lo(), **{"grip_l.w": 0, "head.pitch": -1, "fing_l.curl": .5}))],
        dict(U, **{"head.stab": 0, "arm_l.pout": 1.2, "arm_l.pdown": .7, "arm_l.pback": 0, "grip_l.cx": -.02, "grip_l.cy": 0, "grip_l.cz": .03}), lag=.5)
    P, t, _ = r
    _, _, _, G, X = evaluate(rig, P)
    H = G["head"]
    q = X["head"] + xf.mv(H, np.array([.052 + .032 * wide, my - .022 - .022 * wide, mz + .022]) - rig.J["head"])
    u = xf.sm(.18, .31, t) * (1 - xf.sm(.66, .78, t))
    for n, v in (("", (q - X["chest"]) / A), ("h", xf.mv(H, xf.unit([-.20, .70, -.60]))), ("e", xf.mv(H, xf.unit([-.15, .62, .77])))):
        for i, c in enumerate("xyz"):
            P["grip_l." + n + c] = P["grip_l." + n + c] * (1 - u) + v[:, i] * u
    add("call", r)

    # ---- plant: down on one knee's worth of bend, both hands bring it to the snow, and then lie flat on the snow to either side of it, with the weight of the body on them
    gz, short = .44 * L + .15, float(np.clip((.50 - rig.arm) / .18, 0, 1))
    both = lambda y, z, x=.10: dict(at("l", (x, y, z), xf.unit([-.25, .95, .1]), xf.unit([-.45, -.25, .86]), world=1), **at("r", (-x, y, z), xf.unit([.25, .95, .1]), xf.unit([.45, -.25, .86]), world=1))
    flat = lambda y, z, x=.165 - .03 * short: dict(at("l", (x, y, z), xf.unit([-.98, .06, -.17]), xf.unit([-.17, -.02, .98])), **at("r", (-x, y, z), xf.unit([.98, .06, -.17]), xf.unit([.17, -.02, .98])))
    palm = lambda u: {"grip_l.cx": -.012 - .010 * u, "grip_r.cx": .012 + .010 * u, "grip_l.cz": -.012 + .022 * u, "grip_r.cz": -.012 + .022 * u, "grip_l.auto": .3 * (1 - u), "grip_r.auto": .3 * (1 - u), "fing_l.curl": .6 * (1 - u), "fing_r.curl": .6 * (1 - u)}
    down_ = lambda dp: keyed(.6, [
        (0, dict(stand, **both(rig.J["hips"][1] + .02, .26, .13), **g0(0), **dict(palm(0), **{"fing_l.curl": .5, "fing_r.curl": .88}))),
        (.10, {"fing_l.curl": .6, "fing_r.curl": .6}),
        (.09, dict(both(rig.J["hips"][1] + .04, .32, .11), **g0(.9), **{"h.y": -.13, "h.pitch": 15, "spine.pitch": 10, "chest.pitch": 7, "gaze.pitch": 18, "fL.y": .05, "fL.z": .13})),
        (.15, {"fL.y": 0, "fL.z": .24, "grip_l.w": 1, "grip_r.w": 1}),
        (.22, dict(both(.19, gz - .01, .11), **g0(1), **palm(0), **{"h.y": -.48, "h.pitch": 42, "spine.pitch": 26, "chest.pitch": 22, "gaze.pitch": 32, "aB.shfwd": 12, "aB.shup": -3})),
        (.30, dict(flat(.004, gz - .13 * short), **g0(1), **palm(1), **{"h.y": -.58 - dp, "h.pitch": 52, "h.z": -.04, "spine.pitch": 30 + 45 * max(dp, 0), "chest.pitch": 26 + 45 * max(dp, 0), "gaze.pitch": 32, "fL.z": .24, "fR.z": -.18, "fR.pitch": -38, "aB.shfwd": 16, "aB.shup": -2})),
        (.36, {"wind.y": 0}),
        (.40, dict(flat(.004, gz - .13 * short), **g0(1), **palm(1), **{"h.y": -.59 - dp, "h.pitch": 53, "aB.shup": 4})),
        (.47, dict(flat(.20, gz - .10, .17), **g0(.9), **palm(.5), **{"h.y": -.34, "h.pitch": 24, "spine.pitch": 14, "chest.pitch": 10, "gaze.pitch": 26, "fR.pitch": -22, "fL.z": .24, "fL.y": 0, "aB.shup": 0, "wind.y": -14})),
        (.54, {"fL.y": .05, "fL.z": .10, "grip_l.w": .3, "grip_r.w": .3, "h.y": -.09, "h.pitch": 7, "fR.pitch": -6, "wind.y": -18}),      # the wind keeps the coat down as they come up
        (.6, dict(stand, **both(rig.J["hips"][1] - .05, .16, .22), **g0(0), **dict(palm(0), **{"fing_l.curl": .5, "fing_r.curl": .88})))],
        dict(U, **{"grip_l.world": 1, "grip_r.world": 1, "arm_l.pout": .9, "arm_r.pout": .9, "grip_l.cy": 0, "grip_r.cy": 0, "cloth.heavy": 0}), lag=.3)
    for dp in np.arange(-.10, .19, .02):          # as deep as it takes for both arms to get there
        r = down_(float(dp))
        if evaluate(rig, r[0])[4]["hand_socket_l"][9:13, 1].max() < .030:
            break
    add("plant", r)

    # ---- mantle: hanging from the ledge at the start, standing on it at the end. The palms stay where they are on the stone while the root moves
    c = lambda s: {"cx": -.022 * s, "cy": 0, "cz": -.01}
    hold = dict(at("l", (.17, 0, 0), (-1, 0, .12), (0, 0, 1), w=1, world=1, **c(1)), **at("r", (-.17, 0, 0), (1, 0, .12), (0, 0, 1), w=1, world=1, **c(-1)))
    # at the start the arms are all but straight: whoever is short has jumped for it
    hz0, S_ = .10, rig.J["upper_arm_l"]
    r_ = (.96 - .06 * rig.short) * A + .06
    sh_ = 26 * rig.short                                         # short arms: the shoulders do the rest
    hy0 = (LEDGE[0] - np.sqrt(r_ ** 2 - min(LEDGE[1] + .06 - hz0, .8 * r_) ** 2) - .05 - S_[1]) / L
    hy0 = max(hy0, -.06)
    Y = lambda t: float(root_path(np.array(t))[0]) / L
    over = lambda t, f: hh(LEDGE[0] + f * L) - Y(t)              # hips f leg lengths above the ledge
    hang = lambda t, up: hy0 + up / L - Y(t)                     # hips at a height that belongs to the wall, not to the moving root
    r = keyed(.5, [
        (0, dict({"h.y": hy0, "h.pitch": 4, "h.z": hz0 / L, "spine.pitch": -4, "chest.pitch": -4, "aB.shup": 22 + sh_, "aB.shfwd": .5 * sh_, "lB.ik": 0, "lL.swing": 30, "lL.knee": 56, "lR.swing": 2, "lR.knee": 24, "lB.ankle": -34, "grip_l.w": 1, "grip_r.w": 1, "gaze.pitch": -20, "fB.y": .2, "fB.z": 0})),
        (.09, {"h.y": hang(.09, -.02), "h.pitch": 9, "lL.swing": 66, "lL.knee": 92, "lR.swing": 38, "lR.knee": 78, "aB.shup": 24 + sh_, "h.z": (hz0 - .03) / L, "gaze.pitch": -10}),
        (.19, {"h.y": over(.19, .08), "h.pitch": 34, "h.z": .03, "spine.pitch": 10, "chest.pitch": 6, "lL.swing": 86 - 22 * wide, "lL.knee": 136 + 6 * wide, "lL.ankle": 34, "lR.swing": 20, "lR.knee": 62, "aB.shup": 16 + .6 * sh_, "gaze.pitch": 8}),
        (.27, {"h.y": over(.27, .45 + st.get("step", 0)), "h.pitch": 48, "h.z": .10 - .08 * wide, "spine.pitch": 16, "chest.pitch": 10, "lL.ik": 0, "lL.swing": 140, "lL.knee": 142, "lL.ankle": 52, "grip_l.w": 1, "grip_r.w": 1, "lR.swing": 34, "lR.knee": 96, "aB.shup": 8 - st.get("press", 0), "aB.shfwd": 0, "gaze.pitch": 16, "fL.y": .14, "fL.z": .42, "fR.y": .24, "fR.z": -.10}),
        (.335, {"h.y": -.33, "h.pitch": 42, "h.z": .22, "spine.pitch": 16, "chest.pitch": 10, "lL.ik": 1, "lR.ik": .2, "fL.y": 0, "fL.z": .32, "fR.y": .27, "fR.z": .02, "lR.swing": 96, "lR.knee": 116, "grip_l.w": .8, "grip_r.w": .8, "gaze.pitch": 14}),
        (.41, {"h.y": -.24, "h.pitch": 26, "h.z": .07, "spine.pitch": 10, "chest.pitch": 6, "lR.ik": 1, "fR.y": .12, "fR.z": .02, "fR.pitch": -14, "grip_l.w": .2, "grip_r.w": .2, "aB.shup": 2, "gaze.pitch": 8}),
        (.46, {"h.y": -.09, "h.pitch": 12, "h.z": .02, "fR.y": 0, "fR.z": -.02, "fR.pitch": 0, "grip_l.w": 0, "grip_r.w": 0}),
        (.5, dict(stand, **{"lB.ik": 1, "grip_l.w": 0, "grip_r.w": 0}))],
        dict(U, **hold, **{"arm_l.pout": 1.0, "arm_r.pout": 1.0, "arm_l.pdown": .7, "arm_r.pdown": .7, "arm_l.pback": .5, "arm_r.pback": .5, "fing_l.curl": .12, "fing_r.curl": .12, "head.stab": .8, "wind.y": -2.5}), lag=.2)
    y, z = root_path(r[1])
    r[0]["foot_l.z"] = np.where(r[1] > .32, (PATHS["mantle"]["root"]["forward"][0] - z) / L, r[0]["foot_l.z"])      # once down, it stays where it stands
    for k in "lr":
        r[0]["grip_%s.y" % k], r[0]["grip_%s.z" % k] = LEDGE[0] - y, LEDGE[1] + .075 - z
    add("mantle", r)

    # ---- stagger: hit hard, one step to catch it, the arms late
    add("stagger", keyed(.6, [
        (0, stand),
        (.06, dict(twist(-24, -22, 7), **{"h.y": -.07, "h.z": -.12, "h.pitch": -11, "h.roll": 3, "head.pitch": 15, "aL.swing": 46, "aR.swing": 32, "aL.abd": 38, "aR.abd": 46, "aB.elbow": 36, "aB.shup": 12, "fR.y": .05, "fR.z": -.06, "fL.pitch": 10})),
        (.16, dict(twist(-32, -8, 9), **{"h.y": -.17, "h.z": -.26, "h.pitch": -4, "h.roll": 5, "h.yaw": -14, "head.pitch": 7, "aL.swing": 60, "aR.swing": -16, "aL.abd": 60, "aR.abd": 72, "aB.elbow": 22, "fR.y": 0, "fR.z": -.50, "fR.x": .14, "fR.yaw": 40, "fL.pitch": 20})),
        (.27, dict(twist(-14, 22, 2), **{"h.y": -.25, "h.z": -.27, "h.pitch": 15, "h.roll": 1, "h.yaw": -12, "head.pitch": -6, "aL.swing": 14, "aR.swing": 40, "aL.abd": 40, "aR.abd": 44, "aB.elbow": 52, "aB.shup": 2, "fR.pitch": -14, "fL.pitch": 4})),
        (.38, dict(twist(-4, 16), **{"h.y": -.19, "h.z": -.17, "h.pitch": 11, "h.yaw": -5, "aL.swing": 2, "aR.swing": 22, "aB.abd": 24, "fR.z": -.48, "fR.y": 0, "fR.pitch": -32, "fL.pitch": 0})),
        (.50, dict(twist(2, 5), **{"h.y": -.07, "h.z": -.03, "h.pitch": 4, "h.yaw": 0, "fR.y": .07, "fR.z": -.18, "fR.x": .08, "fR.pitch": -14, "head.pitch": -2})),
        (.6, dict(stand, **{"head.pitch": -1}))], dict(U, **{"head.stab": .3}), lag=.9))

    # ---- open: fingers under the rim, a heave that nearly fails, then the lid flies up

    def rim(t):
        a = np.radians(lid(t))
        return LID["rim"] + LID["depth"] * np.sin(a), LID["front"] + LID["depth"] * (1 - np.cos(a))
    under = lambda t, w=1.0, dy=0.0: (lambda y, z: dict(at("l", (.17, y + dy, z), xf.unit([.96, -.05, .2]), xf.unit([-.12, -.10 + .8 * np.sin(np.radians(lid(t))), .95])), **at("r", (-.17, y + dy, z), xf.unit([-.96, -.05, .2]), xf.unit([.12, -.10 + .8 * np.sin(np.radians(lid(t))), .95])),
                                                        **g0(w)))(*[float(v) for v in rim(np.array(t))])
    low = min(-.36, hh(.29 + .52 * L))
    deep = max(wide, st.get("deep", 0))                          # who has to stay down longer to keep hold of the rim
    past = lambda y, z, w: dict(at("l", (.20, y, z), xf.unit([.7, .4, .5]), xf.unit([-.1, .75, .65])), **at("r", (-.20, y, z), xf.unit([-.7, .4, .5]), xf.unit([.1, .75, .65])), **g0(w))
    ch_ = rig.J["chest"][1]
    r = keyed(1.0, [
        (0, dict(stand, **under(0, 0, .25))),
        (.12, dict(under(.12, .8, .10), **{"h.y": -.24, "h.pitch": 28, "spine.pitch": 14, "chest.pitch": 10, "gaze.pitch": 26, "fL.y": .04, "fL.z": .05})),
        (.24, dict(under(.24), **{"h.y": low, "h.pitch": 46, "h.z": -.06, "spine.pitch": 24, "chest.pitch": 20, "gaze.pitch": 34, "fL.y": 0, "fL.z": .10, "fR.z": -.12, "fL.x": .12, "fR.x": .12, "aB.shfwd": 18, "aB.shup": -8})),
        (.36, dict(under(.36), **{"h.y": low + .035, "h.pitch": 48, "h.z": -.11, "spine.pitch": 18, "chest.pitch": 12, "gaze.pitch": 28, "aB.shup": -2, "fR.pitch": -8, "h.x": .008})),
        (.43, dict(under(.43), **{"h.y": low + .025, "h.x": -.010, "chest.roll": 1.5, "chest.pitch": 15})),
        (.50, dict(under(.50), **{"h.y": low + .05, "h.z": -.12, "h.x": .010, "chest.roll": -1.5, "chest.pitch": 9, "aB.shup": 2})),
        (.58, dict(under(.58), **{"h.y": low + .08 - .03 * deep, "h.pitch": 44 + 5 * deep, "h.z": -.11, "h.x": -.004, "chest.roll": 0, "chest.pitch": 8, "spine.pitch": 14, "gaze.pitch": 26})),
        (LET_GO, dict(under(LET_GO), **{"h.y": -.20 - .14 * deep, "h.pitch": 24 + 14 * deep, "h.z": .02, "h.x": 0, "spine.pitch": 6, "chest.pitch": 2, "aB.shup": 4, "fR.pitch": -18})),
        (.80, dict(past(ch_ - .02, .92 * A + .06, .9), **{"h.y": -.06, "h.pitch": 9, "h.z": .07, "spine.pitch": 1, "chest.pitch": -4, "aB.shup": 6, "gaze.pitch": 18, "fL.z": .10, "fL.y": 0, "fR.z": -.12, "fR.pitch": -22})),
        (.90, dict(past(ch_ - .16, .60 * A, .5), **{"h.y": -.035, "h.pitch": 5, "h.z": .03, "chest.pitch": 0, "aB.shup": 1, "fL.y": .05, "fL.z": .05, "fR.pitch": -8, "gaze.pitch": 22})),
        (1.0, dict(stand, **past(ch_ - .26, .35 * A, 0), **{"gaze.pitch": 12}))],
        dict(U, **{"grip_l.world": 1, "grip_r.world": 1, "arm_l.pout": .7, "arm_r.pout": .7, "arm_l.pdown": 1.0, "arm_r.pdown": 1.0, "fing_l.curl": .55, "fing_r.curl": .55, "grip_l.auto": .35, "grip_r.auto": .35, "grip_l.cx": -.012, "grip_r.cx": .012,
                   "grip_l.cz": .03, "grip_r.cz": .03, "grip_l.cy": 0, "grip_r.cy": 0}), lag=.3)
    y, z = rim(np.clip(r[1], 0, LET_GO))
    on = (r[1] > .23) & (r[1] < LET_GO + .01)
    for k in "lr":
        r[0]["grip_%s.y" % k], r[0]["grip_%s.z" % k] = np.where(on, y, r[0]["grip_%s.y" % k]), np.where(on, z, r[0]["grip_%s.z" % k])
    add("open", r)


def flight(rig, st, hg, hb, add, keyed):
    """hg: the hanging pose with both fists on the bar, hb: its base. The chest is the sail, so its pitch and roll are the wing's."""
    sg = st.get("shrug", 0)
    gl = dict(hg, **{"h.pitch": 47, "spine.pitch": -9, "chest.pitch": -12, "lL.swing": -8, "lL.knee": 10, "lR.swing": -2, "lR.knee": 24, "lB.ankle": -52})
    gb = dict(hb, **{"gaze.pitch": 10, "wind.z": -9.5, "wind.y": 2.0})
    for s, name, i, o in ((1, "glide_l", "L", "R"), (-1, "glide_r", "R", "L")):
        # the weight goes to the inside: hips and legs swing over, the inner knee tucks, the head looks where it is going
        p = dict(gl, **{"h.roll": -s * 24, "h.yaw": -s * 6, "spine.roll": -s * 4, "spine.yaw": 0, "chest.roll": -s * 6, "chest.yaw": 0, "h.x": s * .10, "h.pitch": 50, "l%s.swing" % i: 26, "l%s.knee" % i: 66, "l%s.abd" % i: 12, "l%s.swing" % o: -10,
                        "l%s.knee" % o: 8, "l%s.abd" % o: 10, "gaze.yaw": s * 27, "gaze.roll": s * 12, "a%s.shup" % i: 12 + sg, "a%s.shup" % o: 25 + sg})
        b = dict(gb, **{"wind.x": -s * 2.6})
        add(name, keyed(2.4, [
            (0, p), (.7, {"h.roll": -s * 27, "h.yaw": -s * 7, "l%s.knee" % i: 72, "l%s.swing" % o: -7, "gaze.yaw": s * 30, "h.pitch": 48}),
            (1.5, {"h.roll": -s * 21, "h.yaw": -s * 5, "l%s.knee" % i: 60, "l%s.swing" % i: 21, "l%s.swing" % o: -13, "l%s.knee" % o: 14, "gaze.yaw": s * 25, "h.pitch": 52}), (2.4, p)], b, True, 1.2))
    dv = dict(gl, **{"h.pitch": 80, "spine.pitch": -14, "chest.pitch": -18, "lB.swing": -8, "lB.knee": 3, "lB.abd": 1, "lB.ankle": -62, "aB.shup": 14 + sg, "h.y": .03, "neck.pitch": -10})
    add("glide_dive", keyed(1.6, [       # an arrow: legs shut, toes out, only the feet tremble
        (0, dv), (.4, {"h.roll": 2.5, "lL.swing": -5, "lR.swing": -10, "lL.knee": 7}), (.8, {"h.roll": 0, "h.pitch": 81.5, "lL.swing": -10, "lR.swing": -6, "lR.knee": 7, "lL.knee": 3}), (1.2, {"h.roll": -2.5, "lR.knee": 3}), (1.6, dv)],
        dict(gb, **{"gaze.pitch": 26, "wind.z": -17, "wind.y": 5.0}), True, .7))
    fl = dict(gl, **{"h.pitch": -8, "spine.pitch": 0, "chest.pitch": -6, "h.y": .02, "h.z": .16, "lL.swing": 44, "lL.knee": 34, "lR.swing": 28, "lR.knee": 46, "lB.ankle": 4, "lB.abd": 8, "aB.shup": 24 + sg, "neck.pitch": 6})
    add("glide_flare", keyed(2.4, [      # sails back, feet first, looking for the ground
        (0, fl), (.6, {"h.roll": 3, "lL.swing": 40, "lL.knee": 42, "lR.swing": 34, "lR.knee": 38, "h.pitch": -6}), (1.2, {"h.roll": 0, "lL.swing": 34, "lL.knee": 46, "lR.swing": 42, "lR.knee": 34, "h.pitch": -10}),
        (1.8, {"h.roll": -3, "lL.swing": 40, "lL.knee": 38, "lR.swing": 36, "lR.knee": 40}), (2.4, fl)], dict(gb, **{"gaze.pitch": 22, "wind.z": -4.5, "wind.y": 5.0, "coat.lift": 6}), True, 1.3))
