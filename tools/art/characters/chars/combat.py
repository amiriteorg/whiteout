"""Weapon clips for the upper body, laid by the game over running legs. Nothing here turns the hips or moves a foot: every clip starts and ends in
the plain stance from the hips down, and all the twist sits in spine and chest. A one-shot begins and ends in the pose of the loop it belongs to.

Hand targets (grip_*.x/y/z) are arm lengths from the chest joint in the model's axes; what must fit a weapon is given in metres and divided by the arm.
EVENTS lists the moments the game needs: when the string lets go, when the edge lands."""
import numpy as np
from . import xf
from . import arsenal as W
from .pose import SEAT

LOOPS = {"bow_aim": 2.4, "crossbow_aim": 2.4, "staff_aim": 2.4, "staff_charge": 1.2, "axe_ready": 2.4, "shield_up": 2.4, "lantern": 2.4, "sword_ready": 2.4, "sword_guard": 2.4}
SHOTS = {"staff_gather": 26 / 30.0, "bow_draw": W.BOW_T, "bow_loose": .35, "crossbow_fire": .4, "crossbow_reload": W.XB_T, "staff_bolt": .35, "staff_orb": .5, "axe_a": .45, "axe_b": .45, "axe_c": .7,
         "shield_hit": .3, "shield_parry": .35, "shield_bash": .65, "sword_a": .45, "sword_b": .45, "sword_c": .7, "sword_thrust": .55, "sword_parry": .35}
UPPER = list(LOOPS) + list(SHOTS)
F_ = 1 / 30.0
K_ = 1 / 60.0                # the game counts in these: BLOWS.land in weapon.gd, times the pace of the sword
EVENTS = {"bow_draw": {"full": W.BOW_T}, "bow_loose": {"release": 0.0}, "crossbow_fire": {"release": 0.0}, "crossbow_reload": {"pull": W.XB_PULL[0], "latch": W.XB_PULL[1], "bolt": 41 * F_},
          "staff_bolt": {"release": 4 * F_}, "staff_orb": {"release": 6 * F_}, "axe_a": {"strike": 5 * F_}, "axe_b": {"strike": 5 * F_}, "axe_c": {"strike": 9 * F_},
          "shield_parry": {"strike": 3 * F_}, "shield_bash": {"strike": 6 * K_}, "sword_a": {"strike": 7 * K_}, "sword_b": {"strike": 7 * K_}, "sword_c": {"strike": 13 * K_}, "sword_thrust": {"strike": 6 * K_},
          "sword_parry": {"strike": 3 * F_}}


def az(deg, up=0.0):
    """A direction: degrees to the left of straight ahead, degrees up."""
    a, u = np.radians(deg), np.radians(up)
    return np.array([np.sin(a) * np.cos(u), np.sin(u), np.cos(a) * np.cos(u)])


def at(k, p=None, h=None, e=None, o=None, **kw):
    """Shorthand for one hand's target."""
    g = "grip_%s." % k
    r = {}
    for pre, v in (("", p), ("h", h), ("e", e), ("o", o)):
        if v is not None:
            r.update({g + pre + a: float(b) for a, b in zip("xyz", v)})
    r.update({g + a: b for a, b in kw.items()})
    return r


def twist(yaw, pitch=0.0, roll=0.0):
    """Yaw shared by spine and chest, so the shoulders turn without the hips."""
    return {"spine.yaw": .42 * yaw, "chest.yaw": .58 * yaw, "spine.pitch": .45 * pitch, "chest.pitch": .55 * pitch, "spine.roll": .5 * roll, "chest.roll": .5 * roll}


def pole(k, yaw, out, down, back):
    """Where the elbow pokes, given in the model's axes for a chest turned by yaw."""
    s = 1 if k == "l" else -1
    a = np.radians(yaw)
    x, z = s * out, -back
    x, z = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)
    return {"arm_%s.pout" % k: s * x, "arm_%s.pdown" % k: down, "arm_%s.pback" % k: -z}


def upper(rig, st, B, add, keyed):
    A = rig.arm
    m = lambda *v: np.array(v, float) / A                       # metres
    a_ = np.array
    # the straight arm is as long as the arm is: small people hold the bow nearer, everyone draws it as far
    big = np.clip((A - .395) / .09, 0, 1.2)
    short = rig.short                                            # and whose arms are shorter still brings the crossbow in and the left shoulder forward
    U = dict(B, **{"head.stab": .95, "gaze.pitch": 2, "gaze.yaw": 0, "gaze.roll": 0, "cloth.calm": .8, "neck.yaw": 0, "head.yaw": 0, "head.roll": 0})

    # ---- short bow. Left fist on the grip, three fingers on the string; the draw is linear, so the game can hold it anywhere
    # The string at full draw is a straight line from each limb's tip to the fingers, and it has to pass the face and the chest. Where a hero's own build is in
    # its way, bow says how: x to the left, z ahead (metres; less than nothing is to the right), up more upright (degrees), turn the chest further side-on, that shoulder with it
    bw = dict(dict(x=0, z=0, up=0, turn=0), **st.get("bow", {}))
    turn = -58 - bw["turn"]
    side = -.098 - .022 * big + bw["x"]
    full = m(side, .190 + .030 * big, .500 + .095 * big + bw["z"])
    bh, be = xf.unit([-.99 * np.tan(np.radians(5.8 - bw["up"])), .99, .04]), a_([0, 0, 1.0])
    low = m(.010, .030, .335 + .05 * big)
    string = dict(cx=.014, cy=0, cz=.026)
    bow = dict(U, **at("l", full, bh, be, w=1), **at("r", h=(.05, 1, 0), e=(-.10, 0, 1), o=(0, W.NOCK_Y, -W.bow_nock(9)), w=1, on=1, auto=.45, **string),
               **{"fing_l.curl": 1, "fing_r.curl": .62, **pole("r", turn, .75, .30, 1), **pole("l", turn, .5, .8, 0),
                  "arm_r.shfwd": -20, "arm_l.shfwd": 12 + bw["turn"], "arm_r.shup": 6, "arm_l.shup": 0, "gaze.roll": 5, "neck.pitch": 3}, **twist(turn, 1))
    ready = dict(at("l", low, xf.unit([-.42, .90, -.05]), xf.unit([-.12, -.42, .90])), **twist(-14, 7), **{"arm_r.shfwd": 6, "arm_l.shfwd": 6, "arm_r.shup": 1, "arm_l.shup": 1, "gaze.roll": 0, "gaze.pitch": 5,
                 "arm_r.pout": .9, "arm_r.pdown": .8, "arm_r.pback": .5, "grip_r.auto": .75})
    aim = {k: bow[k] for k in ready}
    r = keyed(W.BOW_T, [(0, ready), (.24, dict(at("l", low * .35 + full * .65 + m(0, .035, .015), xf.unit([-.24, .97, -.02]), xf.unit([-.03, .02, 1])), **twist(-36 - .6 * bw["turn"], 1), **{"arm_r.pdown": .5, "gaze.pitch": 2})),
                        (.46, dict(at("l", full + m(0, .012, .004), bh, be), **twist(turn + 4, -1), **{"arm_r.shup": 9})), (W.BOW_T, aim)], bow, lag=.5)
    r[0]["grip_r.oz"] = -W.bow_nock(r[1])
    add("bow_draw", r)
    s_ = lambda dx, dy: at("l", full + m(dx, dy, 0))
    add("bow_aim", keyed(2.4, [(0, aim), (.6, dict(s_(.002, .004), **{"chest.pitch": -.6, "arm_l.shup": 2, "arm_r.shup": 7.5})), (1.2, dict(s_(-.002, .001), **{"chest.pitch": .4, "arm_r.shup": 6.5})),
                               (1.8, dict(s_(.001, -.003), **{"chest.pitch": 1.2, "arm_l.shup": 0, "arm_r.shup": 5})), (2.4, aim)], bow, True, .8))
    D = W.bow_nock(9)
    nock = lambda z, x=0.0, y=0.0: {"grip_r.ox": x, "grip_r.oy": W.NOCK_Y + y, "grip_r.oz": -z}
    add("bow_loose", keyed(.35, [      # the hand goes straight back past the ear as the bow jumps forward and tips; then both come down to the next arrow
        (0, dict(aim, **nock(D), **{"fing_r.curl": .55})),
        (.05, dict(at("l", full + m(.004, .004, .030), xf.unit([-.12, .97, .22]), be), **nock(D + .080, -.045, -.030), **twist(turn - 6, -2), **{"fing_r.curl": .05, "arm_r.shfwd": -24, "gaze.roll": 4})),
        (.12, dict(at("l", full + m(.004, -.010, .018), xf.unit([-.16, .86, .46 - .30 * short]), xf.unit([0, -.22 + .10 * short, 1])), **nock(D + .065, -.085, -.055), **twist(turn - 4, -1), **{"fing_r.curl": .15})),
        (.22, dict(at("l", (full + low) / 2 + m(0, 0, .02), xf.unit([-.30, .92, .18]), xf.unit([-.05, -.34, .93])), **nock(.33, -.055, -.015), **twist(-34, 3), **{"fing_r.curl": .4, "arm_r.pdown": .3})),
        (.35, dict(ready, **nock(W.BRACE), **{"fing_r.curl": .62}))], bow, lag=.25))

    # ---- crossbow: butt in the shoulder, left hand under the fore stock
    g0 = m(-.088 - .012 * big + .012 * short, .150 + .015 * big, .262 + .045 * big - .048 * short)
    up = a_([0, 1.0, 0])
    fore = dict(at("l", h=xf.unit([.78, 0, .62]), e=xf.unit([-.62, .10, .78]), o=W.XB_FORE + [0, .0, 0], w=1, on=1, auto=.15), **{"fing_l.curl": .55})
    xb = dict(U, **fore, **at("r", g0, up, be, w=1), **{"fing_r.curl": .88, "arm_r.pout": 1.0, "arm_r.pdown": .55, "arm_r.pback": .5, "arm_l.pout": .30, "arm_l.pdown": 1.0, "arm_l.pback": 0, "arm_r.shfwd": -4, "arm_l.shfwd": 15 + 18 * short,
              "arm_r.shup": 6, "arm_l.shup": 1, "gaze.roll": 6, "gaze.pitch": 4, "neck.pitch": 6}, **twist(-34, 6))
    X0 = {k: xb[k] for k in xb if k.split(".")[0] in ("grip_r", "grip_l", "spine", "chest", "arm_r", "arm_l", "gaze", "fing_l", "neck") and not k.endswith(".w")}
    add("crossbow_aim", keyed(2.4, [(0, X0), (.7, dict(at("r", g0 + m(.002, .005, 0), xf.unit([0, 1, -.008])), **{"chest.pitch": 2.2, "arm_r.shup": 7.5, "arm_l.shup": 2.5})),
                                    (1.5, dict(at("r", g0 + m(-.002, -.004, 0), xf.unit([0, 1, .006])), **{"chest.pitch": 3.9, "arm_r.shup": 5})), (2.4, X0)], xb, True, .8))
    add("crossbow_fire", keyed(.4, [
        (0, X0),
        (F_, dict(at("r", g0 + m(-.004, .016, -.050), xf.unit([-.02, 1, -.10]), xf.unit([0, .10, 1])), **twist(-41, -1, -1), **{"arm_r.shfwd": -13, "gaze.pitch": 1, "neck.pitch": 2, "arm_r.shup": 10})),
        (.10, dict(at("r", g0 + m(-.002, .034, -.030), xf.unit([-.03, 1, -.17]), xf.unit([0, .17, 1])), **twist(-39, 1, -1), **{"arm_r.shfwd": -10})),
        (.22, dict(at("r", g0 + m(0, -.006, -.004), xf.unit([0, 1, .03]), xf.unit([0, -.03, 1])), **twist(-33, 8), **{"gaze.pitch": 5})),
        (.4, X0)], xb, lag=.2))
    # reload: muzzle down across the left knee, butt clamped under the right arm, the left arm hauls the string home, a bolt from the belt
    d_ = xf.unit([.30, -.48, .82])                                # where the crossbow looks while it is spanned
    dh = xf.unit(np.cross(d_, [1.0, 0, .0]) * [1, 1, 1])
    dh = dh if dh[1] > 0 else -dh
    wide = float(np.clip((rig.J["upper_arm_l"][0] - .18) / .09, 0, 1.1))           # broad shoulders: the left one comes further round, or the hand does not get across
    lap = m(-.165 + .030 * wide - .03 * big, -.020 - .03 * big, .130 + .03 * big)
    pull = dict(h=(-1, .0, .0), e=(0, -.10, 1.0))
    belt = m(.200 + .03 * big, -.190 - .05 * big, .060)
    st_o = lambda t: (-.004, W.XB_Y + .004, float(W.xb_string(t)))
    hook = dict(cx=-.012, cy=0, cz=.022)
    R = [(0, X0),
         (.14, dict(at("r", g0 + m(.004, .020, -.010), up, be), **twist(-24, 5), **{"grip_l.on": 1})),
         (.34, dict(at("r", lap + m(0, .012, .004), dh, d_), **twist(-22, 19), **{"gaze.pitch": 30, "gaze.roll": 2, "gaze.yaw": 4, "arm_r.shfwd": 4, "arm_r.pout": 1.0, "arm_r.pback": 1.0, "arm_r.shup": 2})),
         (.44, dict(at("r", lap, dh, d_), **twist(-28, 26), **{"gaze.pitch": 33, "arm_l.shfwd": 26, "arm_l.shup": -4})),
         (.62, dict(at("r", lap + m(0, -.012, .006), dh, d_), **twist(-16 - 8 * wide, 23), **{"arm_l.shfwd": 10})),
         (.86, dict(at("r", lap + m(0, .010, -.002), dh, d_), **twist(-3 - 17 * wide, 2 + 6 * wide, -4), **{"arm_l.shfwd": -10 + 16 * wide, "arm_l.shup": 14 - 8 * wide, "gaze.pitch": 30, "neck.pitch": 10})),
         (.93, dict(twist(-2 - 17 * wide, 1 + 6 * wide, -4), **{"arm_l.shup": 14 - 8 * wide, "arm_l.shfwd": -10 + 16 * wide})),
         (1.12, dict(at("r", lap + m(-.004, .020, .010), dh, d_), **twist(8, 12, 4), **{"arm_l.shup": 0, "arm_l.shfwd": -10, "gaze.pitch": 26, "gaze.yaw": 10})),
         (1.34, dict(at("r", lap + m(0, .030, .014), dh, d_), **twist(-8, 14), **{"arm_l.shfwd": 10, "gaze.pitch": 30, "gaze.yaw": 2, "neck.pitch": 8})),
         (1.44, dict(at("r", lap + m(0, .032, .014), dh, d_), **twist(-10, 13))),
         (1.66, dict(at("r", g0 + m(.004, .012, .004), xf.unit([0, 1, .05]), xf.unit([0, -.05, 1])), **twist(-32, 5), **{"gaze.pitch": 6, "gaze.yaw": 0, "gaze.roll": 6, "arm_r.pback": .5})),
         (1.8, X0)]
    r = keyed(W.XB_T, R, xb, lag=.35)
    P, t = r[0], r[1]
    # the left hand by phases: fore stock, string, belt, rail, fore stock
    ph = {"on": [(0, 1), (.95, 1), (1.10, 0), (1.16, 0), (1.32, 1), (1.8, 1)],
          "ox": [(0, 0), (.16, 0), (.36, .055), (.47, -.004), (.92, -.004), (1.0, .06), (1.24, .05), (1.33, .012), (1.42, .010), (1.52, .060), (1.62, 0), (1.8, 0)],
          "oy": [(0, W.XB_FORE[1]), (.16, W.XB_FORE[1] - .02), (.36, W.XB_Y + .05), (.47, W.XB_Y + .004), (.92, W.XB_Y + .004), (1.0, W.XB_Y + .06), (1.24, W.XB_Y + .07), (1.33, W.XB_Y + .016), (1.42, W.XB_Y + .014), (1.52, W.XB_Y + .010), (1.62, W.XB_FORE[1]),
                 (1.8, W.XB_FORE[1])],
          "auto": [(0, .15), (.2, .4), (.45, .5), (.92, .5), (1.1, 1), (1.3, .5), (1.45, .4), (1.62, .15), (1.8, .15)]}
    for k, v in ph.items():
        P["grip_l." + k] = xf.pchip([a for a, _ in v], [b for _, b in v], t)
    fz = W.XB_FORE[2]
    oz = xf.pchip([0, .16, .38, .47, .93, 1.02, 1.24, 1.33, 1.42, 1.52, 1.62, 1.8], [fz, fz + .01, W.XB_REST + .01, W.XB_REST, W.XB_LATCH, W.XB_LATCH + .02, .18, .165, .150, .20, fz, fz], t)
    P["grip_l.oz"] = np.where((t > .46) & (t < .925), W.xb_string(t), oz)
    P["grip_l.x"], P["grip_l.y"], P["grip_l.z"] = [np.full(P.F, v) for v in belt]
    H = [(0, [.78, 0, .62], [-.62, .10, .78]), (.18, [.70, .1, .62], [-.62, .10, .78]), (.36, [-.55, .75, .25], [-.3, 0, .95]), (.46, [-1, .10, 0], [0, -.15, 1]), (.93, [-1, .10, 0], [0, -.15, 1]), (1.06, [-.7, .3, .5], [.1, -.8, .3]), (1.18, [-.7, .1, .5], [0, -1, .1]),
         (1.32, [-.35, .10, -.90], [-.75, -.35, .35]), (1.42, [-.35, .10, -.90], [-.75, -.35, .35]), (1.52, [.30, .90, .20], [-.70, -.1, .60]), (1.62, [.78, 0, .62], [-.62, .10, .78]), (1.8, [.78, 0, .62], [-.62, .10, .78])]
    for i, c in enumerate("xyz"):
        P["grip_l.h" + c] = xf.pchip([a for a, _, _ in H], [b[i] for _, b, _ in H], t)
        P["grip_l.e" + c] = xf.pchip([a for a, _, _ in H], [b[i] for _, _, b in H], t)
        P["grip_l.c" + c] = xf.pchip([0, .30, .46, .93, 1.05, 1.8], [(SEAT * [-1, 1, 1])[i]] * 2 + [(-.014, 0, .024)[i]] * 2 + [(SEAT * [-1, 1, 1])[i]] * 2, t)
    P["fing_l.curl"] = xf.pchip([0, .18, .36, .46, .92, 1.0, 1.10, 1.16, 1.40, 1.48, 1.62, 1.8], [.55, .3, .2, .75, .75, .3, .3, .8, .75, .3, .55, .55], t)
    P["arm_l.pout"] = xf.pchip([0, .3, .5, .9, 1.1, 1.35, 1.6, 1.8], [.30, .8, .9, 1.1, .9, .9, .3, .30], t)
    P["arm_l.pdown"] = xf.pchip([0, .3, .5, .9, 1.1, 1.35, 1.6, 1.8], [1, .8, .5, .35, .2, .8, 1, 1], t)
    P["arm_l.pback"] = xf.pchip([0, .3, .5, .9, 1.1, 1.35, 1.6, 1.8], [0, .2, .4, 1.0, 1.0, .3, 0, 0], t)
    add("crossbow_reload", r)

    # ---- frost staff
    free = {"arm_l.ik": 0}                                       # the left arm keeps the balance
    sp = a_([-.52, .02, .70])
    sh = xf.unit([.20, .72, .66])
    s0 = dict(at("r", sp, sh, xf.unit([.1, -.62, .78])), **twist(9, 5), **{"arm_l.swing": -10, "arm_l.abd": 27, "arm_l.elbow": 48, "arm_l.twist": 20, "arm_l.hflex": 8, "arm_r.shfwd": 9, "arm_r.shup": 2, "arm_l.shfwd": -4, "gaze.pitch": 2,
                "grip_l.w": 0, "fing_l.curl": .25})
    low2 = dict(at("l", h=(0, 1, 0), e=(-.35, 0, .94), o=(SEAT[0], W.STAFF_LOW, SEAT[2]), on=1, auto=.55))
    stf = dict(U, **low2, **s0)
    stf.update({"grip_r.w": 1, "grip_r.auto": .55, "fing_r.curl": 1, "arm_r.pout": .8, "arm_r.pdown": 1.0, "arm_r.pback": .5, "arm_l.pout": .8, "arm_l.pdown": .7, "arm_l.pback": .4})
    add("staff_aim", keyed(2.4, [
        (0, s0), (.7, dict(at("r", sp + [.01, .035, .0], xf.unit([.19, .74, .64])), **{"chest.pitch": 1.4, "arm_l.abd": 30, "arm_l.shup": 3, "arm_r.shup": 4})),
        (1.5, dict(at("r", sp + [-.008, -.02, .012], xf.unit([.21, .70, .68])), **{"chest.pitch": 3.6, "arm_l.abd": 26, "arm_l.elbow": 51, "arm_l.shup": 0, "arm_r.shup": 1})), (2.4, s0)], stf, True, 1.0))
    add("staff_bolt", keyed(.35, [      # a jab with the crystal: back an inch, out, and home
        (0, s0),
        (2 * F_, dict(at("r", sp + [-.05, .10, -.22], xf.unit([.16, .90, .40])), **twist(-7, 0), **{"arm_r.shfwd": -8, "arm_l.swing": 12, "arm_l.abd": 22})),
        (4 * F_, dict(at("r", sp + [.10, .16, .24], xf.unit([.22, .36, .90])), **twist(25, 10), **{"arm_r.shfwd": 20, "arm_l.swing": -34, "arm_l.abd": 38, "arm_l.elbow": 40, "gaze.pitch": 3})),
        (.20, dict(at("r", sp + [.08, .13, .19], xf.unit([.21, .50, .84])), **twist(21, 8), **{"arm_l.swing": -30})),
        (.35, s0)], stf, lag=.2))
    ch = a_([-.24, .66, .46])
    chh = xf.unit([.04, .98, -.16])
    c0 = dict(at("r", ch, chh, xf.unit([.25, .1, .95])), **twist(-20, -7), **{"grip_l.w": 1, "fing_l.curl": 1, "arm_r.shfwd": -6, "arm_r.shup": 14, "arm_l.shfwd": 16, "arm_l.shup": 4, "gaze.pitch": -3, "grip_l.auto": .55, "arm_r.pout": 1.2, "arm_r.pdown": .5,
                "arm_l.swing": 40, "arm_l.abd": 10, "arm_l.elbow": 70})
    stc = dict(stf, **c0)
    sh_ = lambda x, y, z=0: dict(at("r", ch + [x, y, z], xf.unit(chh + a_([x, 0, z]) * 1.2)))
    # from the ready pose to the raised one, evenly, so that the game can stand it anywhere between: bent over the staff, the other hand comes to it close under
    # the first and slides down as it goes up, both heave it against something that does not want to come, the shoulders rise, and the back opens last
    aside = {"arm_l.swing": 40, "arm_l.abd": 10, "arm_l.elbow": 70, "arm_l.pout": .8, "arm_l.pdown": .7}
    low = lambda y: {"grip_l.oy": y}
    add("staff_gather", keyed(SHOTS["staff_gather"], [
        (0, dict({k: stf.get(k, 0) for k in c0} | s0, **low(-.13), **{"arm_r.pout": .8, "arm_r.pdown": 1.0})),
        (5 * F_, dict(at("r", [-.42, .06, .66], xf.unit([.22, .80, .54]), xf.unit([.13, -.45, .87])), **twist(1, 15), **aside, **{"grip_l.w": .6, "fing_l.curl": .35, "arm_r.shup": -4, "arm_l.shup": -3, "arm_l.shfwd": 14, "arm_r.shfwd": 10, "gaze.pitch": 7})),
        (9 * F_, dict(at("r", [-.36, .15, .60], xf.unit([.16, .92, .34]), xf.unit([.18, -.25, .92])), **twist(-4, 18), **low(-.14), **{"grip_l.w": 1, "fing_l.curl": 1, "arm_r.shup": -4, "arm_l.shup": -4, "arm_l.shfwd": 20, "arm_r.shfwd": 9, "gaze.pitch": 8})),
        (15 * F_, dict(at("r", [-.30, .34, .55], xf.unit([.10, .98, .12]), xf.unit([.22, -.05, .95])), **twist(-11, 11), **low(-.23), **{"arm_r.shup": 5, "arm_l.shup": 0, "arm_l.shfwd": 19, "arm_r.shfwd": 3, "gaze.pitch": 4, "arm_r.pout": 1.0, "arm_r.pdown": .75})),
        (21 * F_, dict(at("r", [-.26, .54, .49], xf.unit([.06, .99, -.05]), xf.unit([.24, .05, .95])), **twist(-17, 1), **low(-.32), **{"grip_l.w": 1, "fing_l.curl": 1, "arm_r.shup": 13, "arm_l.shup": 4, "gaze.pitch": 0})),
        (SHOTS["staff_gather"], dict(c0, **low(W.STAFF_LOW)))], stc, lag=.1))
    add("staff_charge", keyed(1.2, [      # gathers: the staff shivers, the back arches and gives
        (0, c0), (.12, sh_(.014, .014)), (.24, dict(sh_(-.012, .024), **twist(-23, -11))), (.36, sh_(.016, .030)), (.48, dict(sh_(-.014, .040), **twist(-26, -14), **{"arm_l.shup": 7})), (.6, dict(sh_(.014, .044), **twist(-26, -15), **{"arm_r.shup": 20})), (.72, sh_(-.014, .038)),
        (.84, dict(sh_(.012, .026), **twist(-24, -12))), (.96, sh_(-.010, .014)), (1.08, sh_(.006, .006)), (1.2, c0)], stc, True, .3))
    add("staff_orb", keyed(.5, [
        (0, c0),
        (3 * F_, dict(at("r", ch + [-.10, .10, -.22], xf.unit([.18, .86, -.52]), xf.unit([.2, .5, .85])), **twist(-34, -15), **{"arm_r.shup": 20})),
        (6 * F_, dict(at("r", [-.42, .40, .92], xf.unit([.24, .30, .92]), xf.unit([.1, -.95, .3])), **twist(22, 16), **{"arm_r.shfwd": 18, "arm_r.shup": 2, "gaze.pitch": 4, "arm_r.pout": .8, "arm_r.pdown": 1.0, "grip_l.w": 1})),
        (.27, dict(at("r", [-.42, .10, .90], xf.unit([.24, .02, .97]), xf.unit([.1, -1, .0])), **twist(28, 23), **{"grip_l.w": 1, "gaze.pitch": 6})),
        (.36, dict(at("r", [-.42, .02, .82], xf.unit([.14, .40, .90])), **twist(20, 14), **{"grip_l.w": 0, "fing_l.curl": .3})),
        (.5, dict(s0, **{"arm_r.pout": .8, "arm_r.pdown": 1.0, "grip_l.auto": .55}))], stc, lag=.2))

    # ---- axe in the right hand, shield on the left arm
    guard = dict(at("l", (.12, -.06, .60), xf.unit([.45, .05, .90]), w=1, face=1), **{"fing_l.curl": 1, "arm_l.pout": 1.1, "arm_l.pdown": .55, "arm_l.pback": .1, "arm_l.shfwd": 8, "arm_l.shup": 0})
    rp, rh = a_([-.62, .10, .56]), xf.unit([-.04, .90, .42])
    r0 = dict(at("r", rp, rh), **twist(-9, 7), **{"arm_r.shfwd": 4, "arm_r.shup": 1, "arm_r.pout": .7, "arm_r.pdown": 1.0, "arm_r.pback": .5, "h.y": B["h.y"], "gaze.pitch": 3}, **{k: v for k, v in guard.items() if not k.endswith((".w", ".face"))})
    ax = dict(U, **guard)
    ax.update(r0)
    ax.update({"grip_r.w": 1, "grip_r.auto": 1, "fing_r.curl": 1, "grip_r.calm": float(st.get("cross", 0) > 0)})
    add("axe_ready", keyed(2.4, [
        (0, r0), (.7, dict(at("r", rp + [0, .03, .01], xf.unit([-.06, .92, .38])), **at("l", (.12, -.035, .60)), **{"chest.pitch": 2.4, "arm_r.shup": 3, "arm_l.shup": 2.5})),
        (1.5, dict(at("r", rp + [.01, -.015, 0], xf.unit([-.02, .88, .46])), **at("l", (.12, -.075, .605)), **{"chest.pitch": 4.6, "arm_r.shup": 0, "arm_l.shup": 0})), (2.4, r0)], ax, True, 1.0))
    left = dict(at("r", (.12, .56, .50), az(108, 42)), **twist(27, 6), **at("l", (.46, -.20, .42), xf.unit([.85, .10, .55])), **{"arm_r.shfwd": 26, "arm_r.shup": 8, "arm_r.pout": .9, "arm_r.pdown": .8, "arm_r.pback": 0, "grip_r.auto": 1 - st.get("cross", 0), "h.y": B["h.y"]})
    add("axe_a", keyed(.45, [          # right to left, from the shoulder
        (0, r0),
        (.075, dict(at("r", (-.86, .52, .06), az(-128, 48)), **twist(-34, -3), **at("l", (.16, .02, .66), xf.unit([.25, .05, .97])), **{"arm_r.shfwd": -16, "arm_r.shup": 10, "arm_r.pout": 1.0, "arm_r.pdown": .7, "arm_r.pback": 1.0})),
        (4 * F_, dict(at("r", (-.56, .42, .80), az(-66, 20)), **twist(-4, 7), **{"arm_r.shfwd": 8, "arm_r.shup": 5})),
        (5 * F_, dict(at("r", (-.10, .27, .97), az(-26, 4)), **twist(17, 12), **at("l", (.38, -.06, .48), xf.unit([.7, .05, .7])), **{"arm_r.shfwd": 18, "arm_r.pback": .3, "h.y": B["h.y"] - .03})),
        (7 * F_, dict(at("r", (.32, .10, .76), az(34, -4)), **twist(34, 13), **{"arm_r.shfwd": 28, "arm_r.shup": 2, "arm_r.pback": 0})),
        (.31, dict(at("r", (.34, .30, .58), az(78, 20)), **twist(34, 9), **at("l", (.48, -.20, .40), xf.unit([.88, .05, .5])))),
        (.45, left)], ax, lag=.15))
    right = dict(at("r", (-.74, .62, .22), az(-150, 52)), **twist(-24, -2), **at("l", (.14, .00, .64), xf.unit([.25, .05, .97])), **{"arm_r.shfwd": -10, "arm_r.shup": 10, "arm_r.pout": 1.0, "arm_r.pdown": .7, "arm_r.pback": .8, "h.y": B["h.y"]})
    add("axe_b", keyed(.45, [          # and back again, the elbow leading
        (0, left),
        (.07, dict(at("r", (.20, .55, .44), az(122, 36)), **twist(36, 8), **{"arm_r.shfwd": 30})),
        (4 * F_, dict(at("r", (.10, .40, .86), az(74, 14)), **twist(15, 9), **{"arm_r.shfwd": 20, "grip_r.auto": 1, "arm_r.pout": 1.1, "arm_r.pdown": .45})),
        (5 * F_, dict(at("r", (-.26, .28, 1.0), az(32, 2)), **twist(-5, 9), **at("l", (.40, -.06, .46), xf.unit([.75, .05, .65])), **{"arm_r.shfwd": 6, "arm_r.shup": 4, "h.y": B["h.y"] - .025})),
        (7 * F_, dict(at("r", (-.86, .20, .50), az(-40, 0)), **twist(-30, 7), **{"arm_r.shfwd": -14, "arm_r.pdown": .7, "arm_r.pback": .5})),
        (.32, dict(at("r", (-.90, .38, .20), az(-108, 26)), **twist(-32, 2), **at("l", (.20, -.02, .60), xf.unit([.35, .05, .93])))),
        (.45, right)], ax, lag=.15))
    add("axe_c", keyed(.7, [           # overhead, with the whole back in it
        (0, right),
        (.13, dict(at("r", (-.46, 1.12, .02), xf.unit([.10, .10, -1])), **twist(-22, -18), **at("l", (.20, .12, .66), xf.unit([.2, .15, .97])), **{"arm_r.shup": 24, "arm_r.shfwd": -6, "arm_r.pout": 1.0, "arm_r.pdown": .2, "arm_r.pback": -.4, "gaze.pitch": 0})),
        (.20, dict(at("r", (-.40, 1.16, .12), xf.unit([.10, -.10, -1])), **twist(-18, -17), **{"arm_r.shup": 26})),
        (8 * F_, dict(at("r", (-.24, .66, .82), xf.unit([.02, .98, .10])), **twist(6, 12), **{"arm_r.shup": 6, "arm_r.shfwd": 14, "arm_r.pback": .2, "arm_r.pdown": .8})),
        (9 * F_, dict(at("r", (-.14, .10, .96), xf.unit([.0, .55, .84])), **twist(16, 26), **at("l", (.44, -.05, .34), xf.unit([.8, .1, .55])), **{"arm_r.shup": -4, "arm_r.shfwd": 18, "h.y": B["h.y"] - .07, "gaze.pitch": 7})),
        (.37, dict(at("r", (-.06, -.34, .78), xf.unit([.0, -.10, 1])), **twist(20, 33), **{"h.y": B["h.y"] - .085, "gaze.pitch": 10})),
        (.45, dict(at("r", (-.10, -.32, .76), xf.unit([.0, .06, 1])), **twist(17, 29), **{"h.y": B["h.y"] - .07})),
        (.7, r0)], ax, lag=.25))

    # ---- shield
    sg = a_([-.24, .16, .70 - st.get("shield", 0)])            # where a hero's own elbow asks for it: shield, arm lengths nearer to the chest; cross, how much less the wrist follows the forearm when the axe has crossed over (it can settle in two ways there)
    fwd = a_([.05, .10, 1.0])
    u0 = dict(at("l", sg, fwd), **at("r", (-.66, -.12, .22), xf.unit([-.10, .72, .69])), **twist(-14, 12), **{"arm_l.shfwd": 14, "arm_l.shup": 7, "arm_l.pout": 1.15, "arm_l.pdown": .40, "arm_l.pback": -.1, "arm_r.shfwd": -8, "arm_r.shup": 3, "arm_r.pout": .8, "arm_r.pdown": .9,
              "arm_r.pback": 1.0, "neck.pitch": 8, "gaze.pitch": 5, "h.y": B["h.y"]})
    sb = dict(ax, **u0)
    add("shield_up", keyed(2.4, [
        (0, u0), (.7, dict(at("l", sg + [0, .02, -.008]), **{"chest.pitch": 5.4, "arm_l.shup": 9})), (1.5, dict(at("l", sg + [.008, -.012, .006]), **{"chest.pitch": 7.4, "arm_l.shup": 6})), (2.4, u0)], sb, True, 1.0))
    add("shield_hit", keyed(.3, [
        (0, u0),
        (F_, dict(at("l", sg + [-.02, .05, -.24], xf.unit([-.10, .26, .96])), **twist(-25, 1, 3), **{"arm_l.shfwd": -2, "arm_l.shup": 13, "neck.pitch": 16, "arm_r.shup": 8, "gaze.pitch": 2, "h.y": B["h.y"] - .02})),
        (.10, dict(at("l", sg + [.02, -.03, -.15], xf.unit([.05, .16, .98])), **twist(-21, 13, 1), **{"h.y": B["h.y"] - .03})),
        (.19, dict(at("l", sg + [.01, .015, .035], xf.unit([0, .03, 1])), **twist(-12, 13), **{"neck.pitch": 9})),
        (.3, u0)], sb, lag=.15))
    add("shield_parry", keyed(.35, [      # knocks it aside: rim first, out to the left
        (0, u0),
        (F_, dict(at("l", sg + [-.12, -.02, -.06], xf.unit([-.22, .05, .97])), **twist(-22, 11))),
        (3 * F_, dict(at("l", sg + [.52, .14, .20], xf.unit([.42, .12, .90])), **twist(16, 6, -3), **{"arm_l.shfwd": 12, "arm_l.shup": 10, "arm_r.shfwd": -16, "neck.pitch": 4})),
        (.15, dict(at("l", sg + [.76, .16, -.02], xf.unit([.80, .12, .58])), **twist(27, 4, -4), **{"arm_l.shfwd": 0, "arm_l.shup": 9})),
        (.22, dict(at("l", sg + [.54, .10, .00], xf.unit([.62, .08, .78])), **twist(15, 7, -2))),
        (.35, u0)], sb, lag=.15))
    add("shield_bash", keyed(.65, [       # out of the guard: the left shoulder draws back behind it, then drives it out flat; the forearm stays across, or the face would turn away
        (0, u0),
        (2 * K_, dict(at("l", sg + [.02, -.05, -.22], xf.unit([-.02, .10, .99])), **twist(10, 4, 2), **{"arm_l.shfwd": -8, "arm_l.shup": 4, "neck.pitch": 10})),
        (5 * K_, dict(twist(-30, 19, -3), **{"arm_l.shfwd": 26})),
        (6 * K_, dict(at("l", sg + [-.04, .02, .27], fwd), **{"arm_l.shup": 6, "arm_l.pout": 1.35, "arm_l.pdown": .25, "arm_l.pback": -.5, "arm_r.shfwd": -18, "arm_r.pback": 1.4, "neck.pitch": 6})),
        (9 * K_, dict(at("l", sg + [-.06, .05, .31], xf.unit([.05, .16, .98])), **at("r", (-.80, -.20, -.04), xf.unit([-.20, .80, .56])), **twist(-42, 21, -4), **{"arm_l.shfwd": 30, "gaze.pitch": 7})),
        (.24, dict(at("l", sg + [-.05, .02, .24], fwd), **twist(-38, 19, -3))),
        (.40, dict(at("l", sg + [0, -.02, .02], fwd), **twist(-10, 13), **{"arm_l.shfwd": 14, "arm_l.pout": 1.15, "arm_l.pdown": .40, "arm_l.pback": -.1, "arm_r.shfwd": -10, "arm_r.pback": 1.0})),
        (.65, u0)], sb, lag=.1))

    # ---- short sword, one hand; the other keeps the balance and is never still when the blade isn't
    bal = lambda sw, ab, el, tw=18, hf=8: {"arm_l.swing": sw, "arm_l.abd": ab, "arm_l.elbow": el, "arm_l.twist": tw, "arm_l.hflex": hf}
    rgt = lambda out=.8, down=.9, back=.6, fwd=4, up=2: {"arm_r.pout": out, "arm_r.pdown": down, "arm_r.pback": back, "arm_r.shfwd": fwd, "arm_r.shup": up}
    wp, wh = a_([-.52, -.04, .56]), xf.unit([.20, .70, .68])
    w0 = dict(at("r", wp, wh), **twist(-16, 8), **bal(22, 24, 72), **rgt(), **{"arm_l.shfwd": 6, "arm_l.shup": 2, "h.y": B["h.y"], "gaze.pitch": 3, "neck.pitch": 2, "fing_l.curl": .35})
    sw = dict(U, **w0)
    sw.update({"arm_l.ik": 0, "grip_l.w": 0, "grip_r.w": 1, "grip_r.auto": 1, "fing_r.curl": 1, "grip_r.calm": float(st.get("cross", 0) > 0)})
    add("sword_ready", keyed(2.4, [
        (0, w0), (.7, dict(at("r", wp + [0, .03, .01], xf.unit([.17, .74, .65])), **{"chest.pitch": 5.6, "arm_r.shup": 4, "arm_l.abd": 27, "arm_l.shup": 4})),
        (1.5, dict(at("r", wp + [.012, -.018, 0], xf.unit([.23, .67, .70])), **{"chest.pitch": 7.8, "arm_r.shup": 1, "arm_l.abd": 22, "arm_l.elbow": 76, "arm_l.shup": 1})), (2.4, w0)], sw, True, 1.0))
    # guard: the blade slants across the body from the right hip's side to over the left shoulder, edge out
    gp, gh = a_([-.30, .08, .70]), xf.unit([.60, .76, .25])
    v0 = dict(at("r", gp, gh, xf.unit([-.35, .10, .93])), **twist(-22, 11), **bal(-8, 30, 84, 10), **rgt(1.0, .7, .2, 8, 6), **{"arm_l.shfwd": -4, "arm_l.shup": 5, "neck.pitch": 7, "gaze.pitch": 4, "grip_r.auto": .7})
    gd = dict(sw, **v0)
    add("sword_guard", keyed(2.4, [
        (0, v0), (.7, dict(at("r", gp + [0, .022, -.008], xf.unit([.57, .78, .25])), **{"chest.pitch": 5.0, "arm_r.shup": 8, "arm_l.abd": 33})),
        (1.5, dict(at("r", gp + [.008, -.014, .006], xf.unit([.63, .73, .26])), **{"chest.pitch": 7.2, "arm_r.shup": 5, "arm_l.abd": 28, "arm_l.elbow": 88})), (2.4, v0)], gd, True, 1.0))
    # the shoulders are always two ticks ahead of the hand, and the hand ahead of the point: at the strike the blade stands straight out in front
    lft = dict(at("r", (.14, .34, .56), az(112, 26)), **twist(27, 7), **bal(-26, 34, 52), **rgt(.9, .8, 0, 24, 6), **{"grip_r.auto": 1 - .6 * st.get("cross", 0), "h.y": B["h.y"], "gaze.pitch": 3})
    add("sword_a", keyed(.45, [          # from the right, over the shoulder, flat across and out to the left
        (0, w0),
        (2 * K_, twist(-38, -2)),
        (3 * K_, dict(at("r", (-.84, .50, .06), az(-124, 42)), **bal(56, 16, 58), **rgt(1.1, .6, 1.0, -14, 11))),
        (5 * K_, dict(at("r", (-.62, .42, .74), az(-74, 18)), **twist(8, 8), **rgt(1.0, .7, .5, 10, 6))),
        (7 * K_, dict(at("r", (-.12, .27, 1.0), az(-6, 2)), **twist(27, 12), **bal(6, 34, 52), **rgt(.8, .9, .2, 22, 3))),
        (9 * K_, dict(at("r", (.26, .14, .82), az(58, -6)), **twist(37, 13), **rgt(.8, .9, 0, 30, 1))),
        (13 * K_, dict(at("r", (.40, .10, .54), az(106, -4)), **twist(41, 12), **bal(-40, 40, 40), **rgt(.8, .9, 0, 32, 1))),
        (.31, dict(at("r", (.28, .22, .54), az(114, 14)), **twist(33, 9))),
        (.45, lft)], sw, lag=.1))
    rht = dict(at("r", (-.72, .56, .22), az(-146, 48)), **twist(-26, -2), **bal(40, 20, 60), **rgt(1.0, .7, .8, -10, 10), **{"h.y": B["h.y"], "grip_r.auto": 1, "gaze.pitch": 3})
    add("sword_b", keyed(.45, [          # and back, the elbow first
        (0, lft),
        (2 * K_, twist(42, 9)),
        (3 * K_, dict(at("r", (.24, .44, .42), az(128, 30)), **bal(-44, 38, 44), **rgt(1.1, .5, 0, 32, 8))),
        (5 * K_, dict(at("r", (.10, .38, .84), az(82, 12)), **twist(6, 9), **rgt(1.2, .4, 0, 18, 6), **{"grip_r.auto": 1})),
        (7 * K_, dict(at("r", (-.26, .27, 1.0), az(12, 1)), **twist(-14, 9), **bal(10, 30, 56), **rgt(1.0, .5, .2, 6, 4))),
        (9 * K_, dict(at("r", (-.70, .20, .76), az(-46, -3)), **twist(-31, 8), **rgt(.9, .7, .4, -8, 2))),
        (13 * K_, dict(at("r", (-.92, .20, .34), az(-98, 0)), **twist(-38, 6), **bal(46, 18, 62), **rgt(.9, .7, .6, -16, 2))),
        (.31, dict(at("r", (-.88, .36, .22), az(-122, 24)), **twist(-33, 2))),
        (.45, rht)], sw, lag=.1))
    add("sword_c", keyed(.7, [           # from above: up on the toes of the breath, hang a moment, and down the middle
        (0, rht),
        (5 * K_, dict(at("r", (-.46, 1.02, .10), xf.unit([.06, .42, -.90])), **twist(-28, -17), **bal(74, 20, 46), **rgt(1.0, .2, -.4, -4, 22), **{"gaze.pitch": 1})),
        (8 * K_, dict(at("r", (-.38, 1.12, .12), xf.unit([.10, .12, -.99])), **twist(-24, -20), **rgt(1.0, .2, -.4, 0, 27))),
        (11 * K_, dict(at("r", (-.24, .74, .78), xf.unit([.02, .97, .24])), **twist(8, 14), **rgt(.8, .8, .2, 14, 6))),
        (13 * K_, dict(at("r", (-.13, .14, .98), xf.unit([0, .30, .95])), **twist(17, 26), **bal(-20, 40, 40), **rgt(.8, .9, .4, 20, -3), **{"h.y": B["h.y"] - .06, "gaze.pitch": 7})),
        (17 * K_, dict(at("r", (-.05, -.36, .76), xf.unit([.06, -.34, .94])), **twist(21, 35), **bal(-44, 36, 30), **{"h.y": B["h.y"] - .08, "gaze.pitch": 10})),
        (.40, dict(at("r", (-.08, -.33, .75), xf.unit([.05, -.16, .98])), **twist(18, 30), **{"h.y": B["h.y"] - .065})),
        (.7, w0)], sw, lag=.15))
    pnt = lambda y: xf.unit([.06, y, .97])
    add("sword_thrust", keyed(.55, [     # out of the guard: the fist drops to the ribs, the point finds its line, the back leg's push comes up through the shoulder
        (0, v0),
        (2 * K_, twist(-40, 3)),
        (3 * K_, dict(at("r", (-.52, -.06, .30), xf.unit([.36, .62, .70]), xf.unit([-.25, -.45, .80])), **bal(52, 12, 40), **rgt(.7, .6, 1.4, -14, 6), **{"grip_r.auto": .35})),
        (5 * K_, twist(18, 13)),
        (6 * K_, dict(at("r", (-.16, .02, .97), pnt(.14), xf.unit([-.10, -.80, .45])), **bal(-20, 30, 24), **rgt(.6, 1.0, .5, 24, 4), **{"gaze.pitch": 4, "neck.pitch": 2})),
        (9 * K_, dict(at("r", (-.11, .05, 1.0), pnt(.12)), **twist(32, 16), **bal(-46, 34, 16), **rgt(.6, 1.0, .5, 30, 5))),
        (.22, dict(at("r", (-.13, .04, .97), pnt(.16)), **twist(29, 15))),
        (.36, dict(at("r", (-.36, .00, .62), xf.unit([.26, .55, .79]), xf.unit([-.25, -.35, .85])), **twist(-4, 12), **bal(-10, 28, 66), **rgt(.8, .8, .5, 8, 4), **{"grip_r.auto": .6})),
        (.55, v0)], gd, lag=.1))
    add("sword_parry", keyed(.35, [      # a beat: the flat meets it and throws it out to the right, the point stays between them
        (0, v0),
        (F_, dict(at("r", gp + [.06, .02, .02], xf.unit([.70, .68, .20])), **twist(-16, 9))),
        (3 * F_, dict(at("r", (-.62, .26, .74), xf.unit([-.20, .93, .30]), xf.unit([-.75, .05, .66])), **twist(-34, 4, -3), **bal(18, 34, 66), **rgt(1.1, .6, .4, 0, 10), **{"neck.pitch": 4})),
        (.15, dict(at("r", (-.78, .28, .58), xf.unit([-.40, .88, .24]), xf.unit([-.85, .05, .50])), **twist(-40, 3, -4))),
        (.22, dict(at("r", (-.60, .20, .64), xf.unit([.05, .95, .30]), xf.unit([-.60, .05, .80])), **twist(-32, 7, -2))),
        (.35, v0)], gd, lag=.1))

    # ---- lantern: held out to the left at the height of the shoulder, clear of the body, so the light falls ahead and the figure stays dark against it.
    # The palm looks down and the bail lies across; what is in the right hand hangs low
    lp, lh, le = a_([max(.80, .335 / rig.arm), .17, .66]), xf.unit([-.90, .02, .44]), xf.unit([.44, -.08, .90])
    l0 = dict(at("l", lp, lh, le), **twist(7, 3), **{"arm_l.shup": 7, "arm_l.shfwd": 10, "arm_r.swing": -7, "arm_r.abd": 15, "arm_r.elbow": 26, "arm_r.shfwd": -3, "arm_r.shup": 0, "gaze.pitch": 3, "gaze.yaw": 0})
    lan = dict(U, **l0)
    lan.update({"arm_r.ik": 0, "grip_l.w": 1, "grip_l.auto": .25, "fing_l.curl": 1, "arm_l.pout": .75, "arm_l.pdown": 1.0, "arm_l.pback": .1})
    add("lantern", keyed(2.4, [      # the arm tires and is lifted again; the lamp's own `swing` runs in step
        (0, l0), (.7, dict(at("l", lp + [.006, .022, -.004], xf.unit([-.90, .05, .44])), **{"arm_l.shup": 9, "chest.pitch": 1.2, "arm_r.abd": 16.5})),
        (1.6, dict(at("l", lp + [-.006, -.024, .006], xf.unit([-.90, -.02, .45])), **{"arm_l.shup": 5.5, "chest.pitch": 2.4, "arm_r.abd": 14, "gaze.yaw": 3})), (2.4, l0)], lan, True, 1.0))
