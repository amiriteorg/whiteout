"""The arctic fox of docs/concept/turnaround-beasts-small.jpg: calm white planes, broad cheeks, a brush as long as its legs."""
from .quad import *

TALL, MID = .48, .0
HIGH, FUR, SIDE, LOW, DEEP, DARK = lin("#E0D7CF"), lin("#D3C9BF"), lin("#C3B7AB"), lin("#AFA296"), lin("#8E8277"), lin("#5C544F")
HIDDEN = {"back": ("front",)}


def form():
    f = Form("arctic_fox")
    hip, sp, ch, nk, hd = ({n: 1.0} for n in ("hips", "spine", "chest", "neck", "head"))
    f.stag = {"hind": .035}
    f.tube("torso", [(0, .58, -.22, .22, .20), (0, .58, -.02, .21, .20), (0, .575, .14, .22, .20), (0, .56, .24, .21, .19)], [hip, sp, ch, ch], .07)
    f.tube("neck", [(0, .60, .27, .18, .19), (0, .68, .36, .165, .17), (0, .74, .42, .16, .14)], [ch, nk, {"neck": .4, "head": .6}], .05)
    f.tube("skull", (0, .76, .44, .165, .135, .12), hd, .04)
    f.tube("muzzle", [(0, .69, .56, .07, .07), (0, .635, .675, .034, .032)], hd, .04, zone="face")
    f.tube("front", [(.115, .50, .21, .09, .12), (.095, .36, .215, .062, .075), (.088, .20, .24, .048, .056), (.088, .07, .26, .046, .052)], [{"chest": .5, "front_upper_l": .5}, {"front_upper_l": .5, "front_lower_l": .5}, {"front_lower_l": .5, "front_cannon_l": .5}, {"front_cannon_l": .5, "front_foot_l": .5}], .04, both=True, leg="front")
    f.tube("front_paw", (.090, .038, .285, .056, .042, .065), {"front_foot_l": 1.0}, .02, both=True, leg="front")
    f.tube("hind", [(.125, .52, -.21, .12, .15), (.125, .36, -.18, .075, .11), (.125, .22, -.27, .048, .055), (.125, .075, -.255, .046, .05)], [{"hips": .5, "hind_upper_l": .5}, {"hind_upper_l": .5, "hind_lower_l": .5}, {"hind_lower_l": .5, "hind_cannon_l": .5}, {"hind_cannon_l": .5, "hind_foot_l": .5}], .04, both=True, leg="hind")
    f.tube("hind_paw", (.127, .038, -.215, .062, .042, .072), {"hind_foot_l": 1.0}, .02, both=True, leg="hind")
    f.tube("tail", [(0, .62, -.36, .09, .10), (0, .44, -.48, .13, .13), (0, .26, -.55, .15, .15), (0, .12, -.61, .09, .09), (0, .035, -.665, .02, .025)], [{"hips": .5, "tail_1": .5}, {"tail_1": 1.0}, {"tail_2": 1.0}, {"tail_3": 1.0}, {"tail_3": 1.0}], .03)
    f.tube("ear", [(.125, .87, .435, .055, .05), (.134, .97, .455, .02, .02)], {"ear_l": 1.0}, .02, both=True, zone="ear")
    return f


# half cross-sections of the face from the nose back: z, then (x, y) from the ridge down to the lip
FACE = [(.692, (0, .668), (.018, .667), (.030, .652), (.031, .630), (.019, .613), (0, .611)),
        (.655, (0, .693), (.025, .691), (.043, .670), (.050, .632), (.030, .606), (0, .604)),
        (.622, (0, .728), (.031, .725), (.056, .705), (.072, .640), (.045, .604), (0, .602)),
        (.590, (0, .792), (.040, .787), (.074, .752), (.104, .665), (.070, .602), (0, .600)),
        (.545, (0, .853), (.052, .846), (.104, .785), (.150, .690), (.095, .608), (0, .598)),
        (.470, (0, .900), (.078, .892), (.152, .824), (.243, .712), (.135, .620), (0, .600)),
        (.405, (0, .900), (.085, .890), (.170, .815), (.222, .700), (.150, .620), (0, .590)),
        (.330, (0, .838, -.085), (.090, .830, -.085), (.176, .775, -.065), (.205, .700, -.015), (.140, .630, .01), (0, .590, .02)),       # the ruff's edge
        (.285, (0, .760, -.09), (.070, .755, -.09), (.130, .720, -.06), (.150, .700, .0), (.100, .660, .01), (0, .640, .02))]
JAW = [(.678, (0, .614), (.013, .614), (.011, .602), (0, .600)), (.630, (0, .608), (.036, .608), (.027, .592), (0, .590)), (.530, (0, .612), (.080, .612), (.055, .594), (0, .588)), (.430, (0, .615), (.090, .615), (.060, .597), (0, .592))]


def build():
    H = TALL
    f = form().load()
    f["skull"][:] = 0, .73, .400, .135, .118, .10
    f["neck"][1:, 3] = .170, .130
    f["neck"][2, 1] -= .035
    f.tube("nape", (0, .685, .235, .160, .115, .130), {"chest": .6, "neck": .4}, .06)
    f["tail"][0, 1:] = .565, -.345, .086, .100
    f["tail"][2:, 3] = .115, .085, .030
    f["tail"][1, 3] = .140
    f["tail"][3:, 1:] = (.160, -.590, .085, .115), (.046, -.622, .045, .078)
    f["front"][1:, 1:] = (.359, .187, .057, .094), (.196, .190, .042, .066), (.051, .205, .042, .046)
    f["front_paw"][2:] = .262, .060, .0435, .070
    f.at(H, MID)
    p = lambda x, y, z: Q([x, y, z - MID]) * H
    zy = lambda *a: [(z * H, y * H) for z, y in a]
    sk = rig(f, head=p(0, .72, .42), jaw=p(0, .64, .52), ears=p(.12, .86, .43), joints=dict(front=zy((.205, .54), (.115, .385), (.205, .185), (.215, .062)), hind=zy((-.22, .55), (-.125, .37), (-.275, .215), (-.255, .062))))
    S = Coat()

    def paint(P, N):
        y, z, x = P[:, 1] / H, P[:, 2] / H + MID, np.abs(P[:, 0]) / H
        c = ramp(y + .22 * N[:, 1], [(.0, LOW), (.18, mix(LOW, SIDE, .5)), (.42, SIDE), (.66, FUR), (.86, HIGH)])
        c = blendc(c, LOW, .8 * xf.sm(-.1, -.7, N[:, 1]) * (1 - .6 * xf.sm(.38, .46, z)))
        c = blendc(c, HIGH, .85 * xf.sm(-.36, -.44, z) * xf.sm(.05, .3, y))                    # the brush is paler than the haunches
        c = blendc(c, DEEP, .5 * xf.sm(.42, .30, y) * xf.sm(.10, .05, x) * xf.sm(-.36, -.30, z))
        c = blendc(c, SIDE, .55 * xf.sm(.40, .50, z) * xf.sm(.75, .2, N[:, 1]))
        return blendc(c, HIGH, .9 * xf.sm(.57, .60, z) * xf.sm(.034, .020, x) * xf.sm(.3, .6, N[:, 1] + .3 * N[:, 2]))        # the top of the muzzle
    paws(S, f, mix(SIDE, FUR, .5), DARK, n=4, heel=1.05, high=1.7)
    net = hide(S, part(f, "body"), 560, .010 * H, paint, lambda P: np.maximum(.6 * xf.sm(.40, .50, P[:, 2] / H + MID), .5 * xf.sm(.26, .10, P[:, 1] / H) * (P[:, 2] > -.36 * H)), crisp=.94, light=.30, step=.095, floor=.008, long_=True, sink=tuck(.33 * H, .50 * H, .73 * H, .72))
    hd = {"head": 1.0}
    loft(S, section(FACE, H, MID), paint, hd, net, crisp=.9, light=.26)
    loft(S, section(JAW, H, MID), lambda P, N: np.repeat(LOW[None], len(P), 0), {"jaw": 1.0})
    eyes(S, net, p(.0755, .750, .575), (.55, .10, .83), .030 * H, .0185 * H, 13, lin("#39322F"), lin("#2B2726"), lid=.62, round_=.62, brow=1.12, sink=.1, catch=.16, shape=[(1.12, .30), (.55, .92), (-.35, .95), (-1.0, .05), (-.80, -.62), (.40, -.76)], glint=lin("#CFC8C2"))
    brow(S, net, [(.044 * H, .757 * H), (.106 * H, .776 * H), (.102 * H, .796 * H), (.050 * H, .786 * H)], FUR, mix(DEEP, DARK, .5), .005 * H)
    mouth(S, net, [(.621 * H, .672 * H), (.617 * H, .640 * H), (.620 * H, .600 * H), (.634 * H, .560 * H)], mix(DEEP, DARK, .6), .008 * H)
    nose(S, p(0, .650, .688), .058 * H, .042 * H, .018 * H, lin("#2F2C2C"), tilt=12)
    for k in "lr":
        ear(S, k, p(.052, .878, .480), p(.196, .768, .405), p(.137, .992, .468), Q([-.02, .01, -.080]) * H, FUR, lin("#6A605A"), HIGH, belly=(.07, .19), edge=.50, full=.85, blunt=.14)
    m = Mover(sk, S, .74 * H, (.0, f.stag["hind"] * H), p(0, .650, .706), tailmin=.004)
    clips(m)
    return sk, S, m.C, m.speeds


def clips(m):
    u = m.u
    m.idle(4.4)
    d = m.bow(.03 * u, 38, **{"chest.pitch": 12, "hips.pitch": 10, "hips.y": -.08 * u, "front_l.z": -.03 * u, "front_r.z": .15 * u, "tail_1.pitch": 6})
    m.down("sniff", 3.0, d)
    m.C["graze"] = m.C["sniff"]
    m.look(1.8, up=8)
    m.go("walk", 1.5, 26, "trot", add={"tail_1.pitch": 6}, high=.8)
    m.go("run", 7.5, 22, "run", sink=.03, mid=(-.14, 0), reach=.7, add={"tail_1.pitch": 8})
    m.jump(.7)
    m.tails()
    print("MOVE", m.report())
