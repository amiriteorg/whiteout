"""The arctic fox of docs/concept/turnaround-beasts-small.jpg: calm white planes, broad cheeks, a brush as long as its legs."""
from .quad import *

TALL, MID = .48, .0
HIGH, FUR, SIDE, LOW, DEEP, DARK = lin("#E9E0D9"), lin("#DED4CB"), lin("#D3C8BE"), lin("#BFB3A8"), lin("#9C9187"), lin("#5C544F")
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
        (.370, (0, .872), (.080, .865), (.160, .805), (.190, .705), (.140, .640), (0, .620))]
JAW = [(.678, (0, .614), (.013, .614), (.011, .602), (0, .600)), (.630, (0, .608), (.036, .608), (.027, .592), (0, .590)), (.530, (0, .612), (.080, .612), (.055, .594), (0, .588))]


def build():
    H = TALL
    f = form().load()
    f["skull"][:] = 0, .75, .420, .135, .118, .10
    f["tail"][4] = 0, .058, -.640, .030, .052
    f.at(H, MID)
    p = lambda x, y, z: Q([x, y, z - MID]) * H
    zy = lambda *a: [(z * H, y * H) for z, y in a]
    sk = rig(f, head=p(0, .72, .42), jaw=p(0, .64, .52), ears=p(.12, .86, .43), joints=dict(front=zy((.215, .54), (.120, .385), (.240, .185), (.255, .062)), hind=zy((-.22, .55), (-.125, .37), (-.275, .215), (-.255, .062))))
    S = Coat()

    def paint(P, N):
        y, z, x = P[:, 1] / H, P[:, 2] / H + MID, np.abs(P[:, 0]) / H
        c = ramp(y + .22 * N[:, 1], [(.0, LOW), (.18, mix(LOW, SIDE, .5)), (.42, SIDE), (.66, FUR), (.86, HIGH)])
        c = blendc(c, LOW, .8 * xf.sm(-.1, -.7, N[:, 1]))
        c = blendc(c, mix(FUR, HIGH, .5), .7 * xf.sm(-.36, -.44, z) * xf.sm(.05, .3, y))                    # the brush is paler than the haunches
        c = blendc(c, DEEP, .5 * xf.sm(.42, .30, y) * xf.sm(.10, .05, x) * xf.sm(-.36, -.30, z))
        return blendc(c, HIGH, .45 * xf.sm(.33, .56, z) * xf.sm(-.05, .5, N[:, 1]))
    paws(S, f, FUR, DARK, lin("#8B8077"), n=4)
    net = hide(S, part(f, "body"), 520, .010 * H, paint, lambda P: np.maximum(.6 * xf.sm(.40, .50, P[:, 2] / H + MID), .5 * xf.sm(.26, .10, P[:, 1] / H) * (P[:, 2] > -.36 * H)), crisp=.5, light=.22, sink=tuck(.455 * H, .52 * H, .73 * H, .82))
    hd = {"head": 1.0}
    loft(S, section(FACE, H, MID), paint, hd, net)
    loft(S, section(JAW, H, MID), lambda P, N: np.repeat(LOW[None], len(P), 0), {"jaw": 1.0})
    eyes(S, net, p(.0755, .750, .575), (.55, .10, .83), .030 * H, .0185 * H, 22, lin("#39322F"), lin("#2B2726"), lid=.7, round_=.66, brow=1.12, tail=.08, sink=.1, catch=.20, glint=lin("#CFC8C2"))
    nose(S, p(0, .650, .688), .058 * H, .042 * H, .018 * H, lin("#2F2C2C"), tilt=12)
    for k in "lr":
        ear(S, k, p(.052, .900, .485), p(.200, .795, .420), p(.137, .992, .468), Q([-.02, -.02, -.105]) * H, FUR, lin("#6A605A"), HIGH, belly=(.07, .19), edge=.42, full=.85)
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
