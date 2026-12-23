"""The black wolf of docs/concept/turnaround-beasts-large.jpg: a wall of slate fur, a mane in long locks, gold eyes.
It hunts people: hollow flanks, an old wound down the ribs, a scar over one eye, frost on the muzzle."""
from .kit import _face
from .leopard import inlay
from .quad import *

TALL = 1.10                     # metres, ground to ear tips
MID = -.02                      # share of the height that becomes z = 0
TOP, SLATE, DEEP, NIGHT, WARM = lin("#6F6E77"), lin("#5A5961"), lin("#4B4A51"), lin("#333237"), lin("#6E6562")
COOL, PALE = lin("#45464E"), lin("#797882")
FROST, FLESH, BLOOD, BONE = lin("#C3CDDA"), lin("#2A171C"), lin("#5E1520"), lin("#E3DCCB")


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


# The mane in three tiers, seen from the side: root (y, z), tip (y, z), width. The last tier is laid first, each covers the roots of the one behind.
MANE = [((.795, .30), (.700, .120), .115), ((.735, .29), (.625, .140), .125), ((.655, .28), (.520, .165), .115),
        ((.865, .40), (.765, .235), .120), ((.785, .40), (.650, .225), .130), ((.710, .40), (.560, .300), .130),
        ((.845, .475), (.775, .360), .095), ((.790, .500), (.672, .375), .110), ((.725, .490), (.600, .425), .095)]


# half cross-sections of the face from the nose back: z, then (x, y) from the ridge down to the lip
FACE = [(.686, (0, .742), (.017, .740), (.027, .722), (.028, .702), (.018, .692), (0, .691)),
        (.645, (0, .764), (.022, .761), (.036, .739), (.040, .706), (.026, .691), (0, .690)),
        (.606, (0, .786), (.024, .783), (.040, .758), (.047, .714), (.034, .698), (0, .695)),
        (.566, (0, .831), (.030, .826), (.047, .786), (.061, .725), (.045, .700), (0, .695)),
        (.518, (0, .866), (.042, .859), (.086, .806), (.093, .735), (.060, .695), (0, .690)),
        (.470, (0, .902), (.055, .894), (.104, .838), (.112, .750), (.080, .690), (0, .680))]
JAW = [(.674, (0, .694), (.014, .694), (.012, .684), (0, .682)), (.630, (0, .698), (.029, .698), (.022, .668), (0, .665)), (.530, (0, .705), (.058, .705), (.042, .675), (0, .668)), (.440, (0, .705), (.060, .705), (.045, .668), (0, .660))]


def wounds(skin, H, p):
    """Three old claw marks down the left ribs and one over the right eye: dark hide cut open, crimson within."""
    n = 0
    dart = lambda a, b, w: [Q(a) * H, (Q(a) * .62 + Q(b) * .38 + w * Q([-(b[1] - a[1]), b[0] - a[0]]) / np.hypot(b[0] - a[0], b[1] - a[1])) * H, Q(b) * H, (Q(a) * .55 + Q(b) * .45 - w * Q([-(b[1] - a[1]), b[0] - a[0]]) / np.hypot(b[0] - a[0], b[1] - a[1])) * H]
    for z, y, l, w in ((.085, .620, .150, .0130), (.030, .628, .190, .0165), (-.030, .618, .140, .0120)):
        for k, c in ((1.0, FLESH), (.62, BLOOD)):
            n += not inlay(skin, p(1.0, y, z), (-1, 0, 0), 0, 0, 0, c, shape=dart((-.32 * l * k, .42 * l * k), (.32 * l * k, -.42 * l * k), w * k ** 1.5), base=DEEP)
    n += not inlay(skin, p(-.066, .800, 1.5), (0, 0, -1), 0, 0, 0, BLOOD, shape=dart((.016, .072), (-.014, -.070), .0062), base=SLATE)
    print("WOUNDS missed", n)


def fangs(S, p):
    """The mouth behind the lips: dark red above and below, the upper fangs show over the lip even when it is shut."""
    for w, y, o in (({"head": 1.0}, .6925, -1.0), ({"jaw": 1.0}, .6985, 1.0)):
        V = Q([p(x, y, z) for x, z in ((-.013, .674), (.013, .674), (.029, .63), (.050, .54), (-.050, .54), (-.029, .63))])
        _face(S, S.add_v(V, w), V, [((0, 1, 2, 3, 4, 5), lin("#4A1F26"))], Q([0, o, 0]))
        for s in (1, -1):
            for x, z, l in ((.0225, .655, .026), (.030, .625, .012)) if o < 0 else ((.0165, .660, .026),):
                r = min(.0065, l * .35)
                V = Q([p(s * (x + a), y - o * .004, z + b) for a, b in ((-r, r * .5), (r, r * .3), (0, -r * 1.4))] + [p(s * x, y + o * l, z - .004)])
                i = S.add_v(V, w)
                for f in ((0, 1, 3), (1, 2, 3), (2, 0, 3)):
                    _face(S, i, V, [(f, BONE)], V[list(f)].mean(0) - V.mean(0))


def build():
    H = TALL
    f = form().load()
    f["skull"][:] = 0, .790, .455, .100, .092, .085
    f["tail"][:] = [(0, .655, -.330, .070, .085), (0, .520, -.445, .056, .100), (0, .385, -.525, .052, .095), (0, .260, -.570, .040, .065), (0, .165, -.605, .025, .040)]
    f["neck"][:, 3:] -= .036, .024                          # room for the mane
    f["torso"][2:, 3] -= .022
    f["torso"][:, 1] -= .006
    f["front"][1:, 2] -= .008
    f["front"][1:, 4] *= 1.10                              # legs a tenth wider from the side
    f["hind"][1:, 4] *= 1.12
    f["torso"][1, 3] -= .014                                # hollow flanks
    f["front"][1:, 3] -= .008
    f["hind"][1:, 3] -= .006
    f["front_paw"][2] -= .008
    f["hind_paw"][2] -= .004
    f.at(H, MID)
    p = lambda x, y, z: Q([x, y, z - MID]) * H
    s2 = lambda y, z: Q([y, z - MID]) * H
    zy = lambda *a: [((z - MID) * H, y * H) for z, y in a]
    sk = rig(f, head=p(0, .80, .44), jaw=p(0, .722, .52), ears=p(.075, .88, .45), joints=dict(front=zy((.215, .56), (.155, .41), (.215, .205), (.235, .065)), hind=zy((-.25, .60), (-.165, .40), (-.355, .225), (-.33, .065))))
    S, skin = Coat(), Coat()

    def paint(P, N):
        y, z, x = P[:, 1] / H, P[:, 2] / H + MID, np.abs(P[:, 0]) / H
        c = ramp(y + .12 * N[:, 1], [(.0, DEEP), (.30, DEEP), (.55, SLATE), (.78, TOP)])
        c = blendc(c, COOL, .7 * xf.sm(.0, -.7, N[:, 1]))
        c = blendc(c, NIGHT, .75 * xf.sm(.42, .30, y) * xf.sm(.075, .045, x) * (N[:, 0] * P[:, 0] < 0))                  # the inner sides of the legs
        c = blendc(c, WARM, .25 * xf.sm(.25, .40, z) * xf.sm(.0, .5, N[:, 2]) * xf.sm(.66, .55, y) * xf.sm(.38, .48, y) * xf.sm(.12, .04, x))
        f_ = xf.sm(.50, .57, z)
        c = blendc(c, SLATE, .8 * f_)
        c = blendc(c, PALE, f_ * xf.sm(.045, .028, x) * xf.sm(.1, .4, N[:, 1] + .6 * N[:, 2]))                               # the wedge from the brow down the muzzle
        c = blendc(c, DEEP, .4 * f_ * xf.sm(.1, -.5, N[:, 1]))
        rime = xf.sm(.585, .690, z + .25 * (.74 - y)) * (.35 + .65 * xf.sm(.0, .5, N[:, 1] + .3 * N[:, 2]))                                    # frost from its own breath
        return blendc(c, FROST, .62 * rime)
    paws(S, f, SLATE, NIGHT, claw=lin("#1C1B1F"), heel=1.05)
    net = hide(skin, part(f, "body", drop=("muzzle",)), 460, .0085 * H, paint, lambda P: xf.sm(.46, .32, P[:, 1] / H) * (P[:, 2] / H > -.42), crisp=.94, light=.34, step=.13, long_=True, sink=tuck(.50 * H, .56 * H, .78 * H, .8))
    loft(skin, section(FACE, H, MID), paint, {"head": 1.0}, net, crisp=.9)
    loft(S, section(JAW, H, MID), lambda P, N: blendc(np.repeat(DEEP[None], len(P), 0), FROST, .5 * xf.sm(.61, .67, P[:, 2:] / H + MID)[:, 0]), {"jaw": 1.0})
    wounds(skin, H, p)
    S.merge(skin)
    fangs(S, p)
    eyes(S, net, p(.0570, .792, .60), (.62, .04, .78), .029 * H, .0094 * H, 24, lin("#E6B43A"), lin("#141317"), lid=.40, round_=.50, brow=1.45, front=True, sink=.0, catch=.12,
         shape=[(1.10, .30), (.45, .85), (-.45, .70), (-1.55, -.95), (-.55, -.85), (.45, -.70)])
    brow(S, net, [(.016 * H, .809 * H), (.082 * H, .832 * H), (.074 * H, .864 * H), (.026 * H, .852 * H)], TOP, lin("#1E1D21"), .009 * H)
    nose(S, p(0, .724, .684), .056 * H, .038 * H, .018 * H, lin("#1B1A1E"), tilt=8)
    for k in "lr":
        ear(S, k, p(.024, .870, .486), p(.124, .832, .448), p(.102, .992, .482), Q([.0, -.02, -.105]) * H, SLATE, lin("#262529"), TOP, edge=.36, deep=.5, belly=(.07, .17), full=.8)
    tone = lambda y: ramp(Q([y]), [(.40, SLATE), (.62, mix(SLATE, TOP, .5)), (.82, TOP)])[0]
    W = lambda r, t, wd, c, **o: wedge(S, f, net, r, t, wd * H, c, **o)
    # breast: two rows and the long middle lock
    W(p(0, .610, .47), p(0, .424, .425), .15, mix(SLATE, WARM, .7), view=False, both=False, roof=.12, light=.04)
    for r, t, wd in (((.105, .640, .42), (.092, .490, .462), .100), ((.045, .650, .48), (.046, .530, .505), .090)):
        W(p(*r), p(*t), wd, mix(SLATE, WARM, .25), view=(.25, 0, 1))
    for i, (r, t, wd) in enumerate(MANE):
        W(s2(*r), s2(*t), wd, tone((r[0] + t[0]) / 2 + .03), lift=(.014, .022, .026)[i // 3] + .004 * (i % 3), light=.13)
    # cheeks: two each side that stand out of the outline in front
    for r, t, wd in (((.090, .835, .50), (.196, .772, .400), .085), ((.095, .765, .53), (.216, .645, .400), .115)):
        W(p(*r), p(*t), wd, mix(SLATE, TOP, .7), view=(.6, .1, .8), roof=.05)
    # the crest, a roof over nape and withers
    for r, t, wd in (((.790, .24), (.741, .081), .20), ((.855, .35), (.817, .184), .19), ((.905, .455), (.891, .303), .16)):
        W(p(0, *r), p(0, *t), wd, TOP, view=(0, 1, 0), both=False, roof=.20, light=.03, thick=.020)
    # the brush: long locks down each side, laid from the tip upwards, then a roof of three over its back
    back = (0, .75, -.65)
    for r, t, wd, k in (((.038, .360, -.550), (.000, .090, -.639), .165, .05), ((.036, .480, -.400), (.030, .274, -.458), .110, .0), ((.044, .450, -.455), (.030, .220, -.505), .125, .05), ((.040, .430, -.570), (.022, .213, -.690), .125, .25),
                        ((.028, .545, -.530), (.010, .386, -.680), .140, .45), ((.050, .540, -.440), (.062, .300, -.580), .175, .2), ((.026, .615, -.420), (.004, .534, -.594), .130, .6)):
        W(p(*r), p(*t), wd, mix(SLATE, TOP, k), lead=(1, .12, -.2), roof=.05, rootw=.62, free=True)
    for r, t, wd, k in (((.415, -.643), (.114, -.659), .190, .15), ((.592, -.511), (.387, -.703), .195, .4), ((.690, -.337), (.536, -.611), .200, .65)):
        W(p(0, *r), p(0, *t), wd, mix(SLATE, TOP, k), lead=back, both=False, roof=.22, ridge=.16, light=.05, thick=.024, at=.5, free=True)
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
    gr = {"neck.pitch": 32, "head.pitch": -27, "chest.pitch": 7, "hips.pitch": 3, "hips.y": -.10 * u, "ears.pitch": -42, "jaw.pitch": 14, "tail_1.pitch": 22, "front_l.z": .09 * u, "front_r.z": -.02 * u}
    m.key("growl", 1.6, [(0, gr), (.2, {"jaw.pitch": 19, "head.yaw": 1.5}), (.4, {"jaw.pitch": 13, "head.yaw": -1.5, "chest.pitch": 8}), (.65, {"jaw.pitch": 22, "head.yaw": 1.5, "neck.pitch": 30}), (.9, {"jaw.pitch": 15, "head.yaw": -1}), (1.2, {"jaw.pitch": 23, "head.yaw": 1, "chest.pitch": 6}), (1.6, gr)], True, breath=2)
    m.key("bite", .6, [(0, dict(gr)), (.14, {"hips.y": -.15 * u, "hips.z": -.08 * u, "neck.pitch": 26, "jaw.pitch": 14, "chest.pitch": 4}), (.26, {"hips.z": .17 * u, "hips.y": -.06 * u, "hips.pitch": -8, "neck.pitch": 6, "head.pitch": -14, "jaw.pitch": 34, "front_l.y": .08 * u, "front_l.z": .22 * u}), (.32, {"jaw.pitch": 0, "neck.pitch": 20, "head.pitch": 0, "hips.z": .19 * u, "front_l.y": 0, "head.roll": 12}),
                       (.42, {"head.roll": -12, "neck.pitch": 26, "hips.pitch": 2, "hips.z": .12 * u}), (.6, dict(gr, **{"hips.z": 0, "head.roll": 0}))], amp=0, tail=0)
    m.tails()
    print("MOVE", m.report())
