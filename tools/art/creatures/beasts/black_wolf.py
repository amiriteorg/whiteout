"""The black wolf of docs/concept/turnaround-beasts-large.jpg: a wall of slate fur, a mane in long locks, gold eyes."""
from .quad import *

TALL = 1.10                     # metres, ground to ear tips
MID = -.02                      # share of the height that becomes z = 0
TOP, SLATE, DEEP, NIGHT, WARM = lin("#6C6B74"), lin("#54535B"), lin("#444349"), lin("#333237"), lin("#6A625F")


def form():
    f = Form("black_wolf")
    hip, sp, ch, nk, hd = ({n: 1.0} for n in ("hips", "spine", "chest", "neck", "head"))
    f.knee = 2
    f.stag = {"front": .035, "hind": .065}
    f.tube("torso", [(0, .60, -.27, .115, .13), (0, .594, -.08, .11, .13), (0, .55, .12, .15, .175), (0, .56, .27, .15, .17)], [hip, sp, ch, ch], .06)
    f.tube("neck", [(0, .62, .26, .17, .19), (0, .74, .38, .17, .16), (0, .80, .46, .14, .12)], [ch, nk, {"neck": .5, "head": .5}], .05)
    f.tube("skull", (0, .80, .50, .12, .10, .10), hd, .04)
    f.tube("muzzle", [(0, .785, .56, .06, .055), (0, .745, .68, .033, .030)], hd, .04)
    f.tube("jaw", [(0, .725, .55, .05, .03), (0, .695, .655, .026, .016)], {"jaw": 1.0}, .02, zone="jaw")
    f.tube("front", [(.095, .56, .20, .085, .13), (.080, .40, .20, .062, .08), (.070, .22, .235, .048, .052), (.072, .075, .255, .05, .046)], [{"chest": .5, "front_upper_l": .5}, {"front_upper_l": .5, "front_lower_l": .5}, {"front_lower_l": .5, "front_cannon_l": .5}, {"front_cannon_l": .5, "front_foot_l": .5}], .035, both=True, leg="front")
    f.tube("front_paw", (.080, .040, .305, .070, .042, .072), {"front_foot_l": 1.0}, .02, both=True, leg="front")
    f.tube("hind", [(.080, .60, -.24, .085, .14), (.075, .42, -.21, .07, .10), (.072, .235, -.345, .042, .05), (.072, .075, -.345, .045, .045)], [{"hips": .5, "hind_upper_l": .5}, {"hind_upper_l": .5, "hind_lower_l": .5}, {"hind_lower_l": .5, "hind_cannon_l": .5}, {"hind_cannon_l": .5, "hind_foot_l": .5}], .035, both=True, leg="hind")
    f.tube("hind_paw", (.078, .040, -.30, .068, .042, .072), {"hind_foot_l": 1.0}, .02, both=True, leg="hind")
    f.tube("tail", [(0, .66, -.33, .05, .06), (0, .52, -.45, .07, .11), (0, .36, -.54, .075, .125), (0, .22, -.59, .05, .08), (0, .12, -.63, .012, .015)], [{"hips": .5, "tail_1": .5}, {"tail_1": 1.0}, {"tail_2": 1.0}, {"tail_3": 1.0}, {"tail_3": 1.0}], .03)
    f.tube("ear", [(.075, .89, .48, .045, .035), (.108, .985, .475, .012, .012)], {"ear_l": 1.0}, .02, both=True, zone="ear")
    return f


# locks on the coat, in shares of the height, seen from the side: root (y, z), tip (y, z), width
MANE = [((.905, .455), (.830, .34), .085), ((.86, .40), (.755, .25), .10), ((.80, .32), (.69, .17), .10), ((.83, .44), (.735, .335), .09), ((.765, .385), (.635, .155), .105), ((.79, .455), (.665, .315), .095),
        ((.755, .435), (.565, .309), .115), ((.70, .47), (.545, .405), .095), ((.72, .29), (.585, .11), .10), ((.66, .37), (.50, .235), .11)]


# half cross-sections of the face from the nose back: z, then (x, y) from the ridge down to the lip
FACE = [(.686, (0, .742), (.017, .740), (.027, .722), (.028, .702), (.018, .692), (0, .691)),
        (.645, (0, .764), (.022, .761), (.036, .739), (.040, .706), (.026, .691), (0, .690)),
        (.603, (0, .788), (.027, .786), (.046, .762), (.051, .714), (.034, .698), (0, .695)),
        (.573, (0, .826), (.033, .822), (.055, .793), (.065, .725), (.045, .700), (0, .695)),
        (.530, (0, .869), (.042, .862), (.083, .815), (.092, .735), (.060, .695), (0, .690)),
        (.470, (0, .902), (.055, .894), (.104, .838), (.112, .750), (.080, .690), (0, .680))]
JAW = [(.674, (0, .694), (.014, .694), (.012, .684), (0, .682)), (.630, (0, .698), (.029, .698), (.022, .668), (0, .665)), (.530, (0, .705), (.058, .705), (.042, .675), (0, .668))]


def build():
    H = TALL
    f = form().load()
    f["skull"][:] = 0, .790, .455, .100, .092, .085
    f["tail"][:, 3] = .055, .078, .088, .066, .012
    f.at(H, MID)
    p = lambda x, y, z: Q([x, y, z - MID]) * H
    s2 = lambda y, z: Q([y, z - MID]) * H
    sk = rig(f, head=p(0, .80, .44), jaw=p(0, .722, .52), ears=p(.075, .88, .45),
             joints=dict(front=[tuple(s2(y, z)[::-1]) for z, y in ((.215, .56), (.155, .41), (.215, .205), (.235, .065))], hind=[tuple(s2(y, z)[::-1]) for z, y in ((-.25, .60), (-.165, .40), (-.355, .225), (-.33, .065))]))
    S = Coat()
    body = part(f, "body", drop=("muzzle",))

    def paint(P, N):
        y, z, x = P[:, 1] / H, P[:, 2] / H + MID, np.abs(P[:, 0]) / H
        c = ramp(y + .10 * N[:, 1], [(.0, NIGHT), (.12, DEEP), (.40, DEEP), (.60, SLATE), (.80, TOP)])
        c = blendc(c, WARM, .55 * xf.sm(.25, .40, z) * xf.sm(.0, .5, N[:, 2]) * xf.sm(.66, .55, y) * xf.sm(.38, .48, y) * xf.sm(.12, .04, x))
        c = blendc(c, NIGHT, .6 * xf.sm(-.2, -.8, N[:, 1]) * xf.sm(.15, .3, y))
        c = blendc(c, mix(SLATE, TOP, .45), .9 * xf.sm(-.37, -.45, z) * xf.sm(.13, .10, x) * xf.sm(.20, .30, y - .5 * (z + .5)))
        c = blendc(c, TOP, .7 * xf.sm(.56, .62, z) * xf.sm(.1, .7, N[:, 1]))
        return blendc(c, DEEP, .8 * xf.sm(.56, .62, z) * xf.sm(.2, -.5, N[:, 1]))
    dense = lambda P: .10 + .90 * xf.sm(.42, .56, P[:, 2] / H + MID)
    net = hide(S, body, 700, .0085 * H, paint, dense, crisp=.6)
    loft(S, section(FACE, H, MID), paint, {"head": 1.0}, net)
    loft(S, section(JAW, H, MID), lambda P, N: np.repeat(DEEP[None], len(P), 0), {"jaw": 1.0})
    toes(S, f, SLATE, NIGHT)
    eyes(S, net, p(.057, .797, .56), (.62, .06, .78), .028 * H, .0125 * H, 22, lin("#E2B23C"), lin("#18171B"), lid=.36, tail=.12, round_=.56, brow=1.3)
    nose(S, p(0, .724, .684), .056 * H, .038 * H, .018 * H, lin("#1B1A1E"), tilt=8)
    for k in "lr":
        ear(S, k, p(.028, .885, .490), p(.122, .850, .455), p(.102, .990, .482), Q([.0, -.02, -.085]) * H, SLATE, lin("#2A292E"), DEEP)
    tone = lambda y: ramp(Q([y]), [(.45, SLATE), (.62, mix(SLATE, TOP, .5)), (.80, TOP)])[0]
    for (y, z), (y1, z1), wd in MANE:
        lock(S, f, net, s2(y, z), s2(y1, z1), wd * H, tone((y + y1) / 2), lift=.05)
    # the crest over the nape and the withers
    for x, r, t, wd in ((.045, (.905, .43), (.05, .891, .302), .085), (.05, (.875, .33), (.065, .815, .184), .105), (.035, (.80, .22), (.03, .742, .081), .11)):
        lock(S, f, net, p(x, *r), p(*t), wd * H, TOP, side=(0, 1, 0), dark=dk(TOP, .08))
    # the cheeks, seen from the front
    for r, t, wd in (((.105, .845, .47), (.165, .827, .42), .06), ((.115, .80, .49), (.196, .772, .40), .075), ((.11, .765, .50), (.212, .645, .385), .10)):
        lock(S, f, net, p(*r), p(*t), wd * H, mix(TOP, SLATE, .3), side=(.6, .1, .8))
    # the bib
    for r, t, wd in (((.10, .665, .45), (.088, .497, .475), .085), ((.045, .665, .50), (.05, .555, .502), .07)):
        lock(S, f, net, p(*r), p(*t), wd * H, mix(SLATE, WARM, .4), side=(.2, 0, 1))
    lock(S, f, net, p(0, .64, .48), p(0, .424, .418), .14 * H, mix(SLATE, WARM, .8), side=False, both=False)
    # rump and brush
    lock(S, f, net, p(.05, .725, -.20), p(.045, .697, -.345), .12 * H, mix(SLATE, TOP, .6), side=(0, 1, 0), dark=mix(SLATE, TOP, .4))
    up = (0, .7, -.7)
    for r, t, wd in (((.60, -.42), (.43, -.515), .13), ((.50, -.47), (.32, -.585), .13), ((.45, -.44), (.268, -.462), .10), ((.36, -.50), (.205, -.520), .11), ((.36, -.61), (.095, -.640), .17)):
        lock(S, f, net, s2(*r), s2(*t), wd * H, mix(SLATE, TOP, .2), lift=.04)
    for r, t, wd, k in (((.34, -.63), (.088, -.640), .17, 0), ((.44, -.61), (.212, -.700), .15, .15), ((.57, -.52), (.382, -.688), .17, .4), ((.69, -.36), (.530, -.602), .15, .6)):
        lock(S, f, net, p(0, *r), p(0, *t), wd * H, mix(SLATE, TOP, k), side=up, both=False, ridge=.10)
    st = f.stag
    m = Mover(sk, S, .73 * H, (st["front"] * H, st["hind"] * H), p(0, .724, .700))
    clips(m)
    return sk, S, m.C, m.speeds


def clips(m):
    u = m.u
    m.idle(4.8)
    d = m.bow(.035 * u, 36, **{"chest.pitch": 12, "hips.pitch": 9, "hips.y": -.10 * u, "front_l.z": -.02 * u, "front_r.z": .16 * u, "tail_1.pitch": 6})
    m.down("sniff", 3.2, d)
    m.C["graze"] = m.C["sniff"]
    m.look(2.0)
    m.go("walk", 1.6, 40, "walk", add={"neck.pitch": 7, "head.pitch": -3})
    m.go("run", 8.0, 24, "run", sink=.03)
    m.jump(.8)
    up = {"neck.pitch": -34, "head.pitch": -40, "chest.pitch": -9, "jaw.pitch": 15, "ears.pitch": -30, "hips.pitch": -3, "hips.y": -.03 * u}
    m.key("howl", 3.4, [(0, {"neck.pitch": 0, "head.pitch": 0, "jaw.pitch": 0, "chest.pitch": 0, "neck.yaw": 0, "hips.pitch": 0}), (.4, {"neck.pitch": 15, "head.pitch": 7, "chest.pitch": 4, "jaw.pitch": 3, "ears.pitch": -8}), (1.05, up), (1.5, {"neck.pitch": -38, "head.pitch": -44, "jaw.pitch": 20, "chest.pitch": -11}), (2.0, {"neck.pitch": -36, "head.pitch": -41, "jaw.pitch": 14, "neck.yaw": 5}),
                        (2.45, {"neck.pitch": -38, "head.pitch": -44, "jaw.pitch": 18, "chest.pitch": -10, "neck.yaw": 0}), (2.85, {"neck.pitch": -18, "head.pitch": -18, "jaw.pitch": 5, "ears.pitch": -12}), (3.4, {"neck.pitch": 0, "head.pitch": 0, "jaw.pitch": 0, "chest.pitch": 0, "ears.pitch": 0, "hips.pitch": 0, "hips.y": 0})], amp=.5)
    gr = {"neck.pitch": 32, "head.pitch": -27, "chest.pitch": 7, "hips.pitch": 3, "hips.y": -.10 * u, "ears.pitch": -42, "jaw.pitch": 6, "tail_1.pitch": 22, "front_l.z": .09 * u, "front_r.z": -.02 * u}
    m.key("growl", 1.6, [(0, gr), (.2, {"jaw.pitch": 9, "head.yaw": 1.5}), (.4, {"jaw.pitch": 5, "head.yaw": -1.5, "chest.pitch": 8}), (.65, {"jaw.pitch": 10, "head.yaw": 1.5, "neck.pitch": 30}), (.9, {"jaw.pitch": 6, "head.yaw": -1}), (1.2, {"jaw.pitch": 11, "head.yaw": 1, "chest.pitch": 6}), (1.6, gr)], True, breath=2)
    m.key("bite", .6, [(0, dict(gr)), (.14, {"hips.y": -.15 * u, "hips.z": -.08 * u, "neck.pitch": 26, "jaw.pitch": 14, "chest.pitch": 4}), (.26, {"hips.z": .17 * u, "hips.y": -.06 * u, "hips.pitch": -8, "neck.pitch": 6, "head.pitch": -14, "jaw.pitch": 34, "front_l.y": .08 * u, "front_l.z": .22 * u}), (.32, {"jaw.pitch": 0, "neck.pitch": 20, "head.pitch": 0, "hips.z": .19 * u, "front_l.y": 0, "head.roll": 12}),
                       (.42, {"head.roll": -12, "neck.pitch": 26, "hips.pitch": 2, "hips.z": .12 * u}), (.6, dict(gr, **{"hips.z": 0, "head.roll": 0}))], amp=0, tail=0)
    m.tails()
    print("MOVE", m.report())
