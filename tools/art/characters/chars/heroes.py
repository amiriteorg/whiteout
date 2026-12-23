"""The four who play, third generation: the figures of docs/concept/expedition-cast.jpg in few, large, calm planes with softened edges, wearing what
docs/04e asks for behind them (pack, bedroll, lantern, a scarf that streams, a coat in tails)."""
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *
from .kit import *
from . import heads, hair, cloth, wander, soft
from .cloth import PEWTER, OLDBRASS
from .players import dims, line, chains


RUST3, CREAM3, PALE3, OLIVE3 = lin("#8C4D3F"), lin("#B4A793"), lin("#998D7A"), lin("#625A46")
SLING = lin("#40352F")
BAG = lin("#54433A")


def gaiter(S, prof, col, n=9, tilt=.14, w=None):
    """A knitted tube round the neck, folded over once. prof: [(y, r)] from inside the coat up."""
    m = Sculpt()
    R = []
    for k, (y, r) in enumerate(prof):
        q = oval(0, r, r * 1.02, r * .98, n, ph=.5 * (k % 2), pw=2.2)
        q[:, 1] = y - q[:, 2] * tilt
        R.append(q)
    m.shell(R, col, w or (lambda p: nw(("chest", .45), ("neck", .55))))
    m = soft.bevel(m, .006, 55, .08)
    S.add(soft.grade(m, .84, 1.08))


def on(cast):
    """Weights of the cloth underneath, for what is sewn to it."""
    return lambda p: cast.ring(math.degrees(math.atan2(p[0], p[2])), p[1])[2]


KEEP = ("adeg", "coat_open", "twist", "calm", "scarf_sim", "hair_sim", "sit_coat", "dead_coat", "dead_back", "dead_back2")


def shrunk(rig, S, k):
    """A finished figure at another size: every length of the body and all that hangs on it, not its angles nor its springs."""
    def f(v):
        return tuple(f(x) for x in v) if isinstance(v, (tuple, list)) else np.asarray(v, float) * k if isinstance(v, np.ndarray) else v * k
    d = {}
    for n, v in rig.d.items():
        if n == "trails":
            d[n] = [dict(c, joints=[np.asarray(p, float) * k for p in c["joints"]], tip=np.asarray(c["tip"], float) * k) for c in v]
        else:
            d[n] = v if n in KEEP else f(v)
    d["hand_s"] = rig.d.get("hand_s", 1.0) * k
    S.v = [np.asarray(v, float) * k for v in S.v]
    return Human(d), S


# ================================================================== KIRA, scout
def scout():
    sc = [(.092, 1.300, -.092), (.166, 1.205, -.165), (.192, .985, -.226), (.212, .745, -.206), (.186, .520, -.262)]
    sb = [(.030, 1.310, -.124), (.060, 1.238, -.244), (.068, 1.075, -.318), (.098, .905, -.322), (.080, .740, -.362)]
    BELT, HEM = 1.012, .660
    plan = wander.skirt_plan(BELT, polar([(0, .100), (90, .122), (180, .100), (270, .122)]), (.625, .600, .575), (.178, .200, .196), .085, 4)
    kb = dict(name="hair_b", parent="head", cloth="hair", joints=[(.060, 1.400, -.098), (.070, 1.368, -.118), (.078, 1.338, -.130)], tip=(.086, 1.306, -.138), k=34.0)
    kc = dict(name="hair_c", parent="head", cloth="hair", joints=[(-.064, 1.400, -.096), (-.076, 1.368, -.114), (-.086, 1.338, -.126)], tip=(-.096, 1.306, -.134), k=30.0)
    hook = np.array([-.142, 1.030, -.236])
    a, b, tr = chains(plan, sc, sb, hook, .56, (kb, kc))
    pk = [((-.050, 1.110, -.176), (.045, 1.110, -.176), .070), ((-.050, 1.02, -.176), (.045, 1.02, -.176), .070), ((-.110, .914, -.182), (.085, .914, -.182), .064)]
    d = dims(.085, .325, .345, .092, .885, 1.055, 1.285, 1.362, .130, 1.206, .225, .205, 15, (-.066, .086, .160, .012), (.0, .970, -.115), sc, 1.0, HEM, .20, .13, coat_open=1, twist=1, hand_s=1.18,
             calm=.30, scarf_sim=dict(k=16.0, k2=9.0, damp=2.6, grav=9.8, drag=1.0, quad=.50, flut=1.0),
             hair_1=(0, 1.415, -.095), hair_2=(0, 1.370, -.125), hair_tip=(0, 1.300, -.145), hair_sim=dict(k=90.0, k2=40.0, damp=5.0, grav=9.8, drag=2.0, flut=.5),
             crown_1=(0, 1.575, -.035), crown_tip=(0, 1.655, -.050), pack=pk, trails=tr, thigh_r=.088, shin_r=.075)
    rig = Human(d)
    S = Sculpt()
    S.people = S.soft = True
    bw = {"chest": .80, "spine": .20}
    gw = soft.coat_w(rig, garment_w(rig, BELT - .03, HEM, split=True), BELT)
    # the body of the coat, bloused over the belt; the yoke runs out over the sleeves
    T = Sculpt()
    soft.torso(T, [(.975, .118, .100, .098), (1.030, .117, .098, .096), (1.066, .136, .113, .113), (1.140, .146, .114, .118), (1.215, .134, .096, .108), (1.262, .088, .072, .086), (1.300, .060, .054, .060)], RUST3, gw, 10)
    soft.yoke(T, rig, RUST3, [(.040, 1.290, 1.180, .070, .086), (.090, 1.264, 1.130, .084, .090), (.135, 1.244, 1.090, .080, .084), (.172, 1.222, 1.086, .073, .077)])
    soft.grade(T, .90, 1.06)
    TC = Cast(T)
    K = soft.tails(S, plan, RUST3, CREAM3, dk(RUST3, .45), gw, .032)
    KC = Cast(K)
    S.sheet(skirt(1.0, .092, .69, .135, range(-60, 61, 30), 3, 0.0, 6), SLATEC_D, .008, w=garment_w(rig, BELT, .60))
    # placket, button, one pocket with a pale edge
    m = Sculpt()
    strap(m, TC, line((3, 1.196), (3, 1.040), 5), .034, .005, RUST3, .001, edge=lt(RUST3, .10))
    S.add(soft.grade(soft.bevel(m, .003, 60, .12), .92, 1.05))
    p, n, w = TC.ring(3, 1.168, .010)
    soft.soft(S, lambda m: m.block(p, (.014, .014, .007), dk(OLDBRASS, .2), xf.ry(3), w=w), .002)
    soft.soft(S, lambda m: cloth.pocket(m, KC, 44, .865, (.082, .085), RUST3, .30, on(KC)), .003, 55, .12, cols=(RUST3,))
    soft.girdle(S, TC, BELT, .058, SLING, IRON, .056, 3)
    m = Sculpt()
    strap(m, KC, [(-4, .978), (-12, .955), (-22, .930)], .024, .006, SLING, .017, edge=lt(SLING, .10))
    S.add(soft.bevel(m, .003, 60))
    soft.belt_bag(S, KC, -36, .872, (.140, .136, .058), BAG, IRON, {"hips": .84, "coat_r_1": .16}, 3)
    S.add(T)
    # pack straps, with their square buckles
    for s in (1, -1):
        m = Sculpt()
        strap(m, TC, [(s * q, y) for q, y in ((50, 1.045), (46, 1.100), (46, 1.160), (53, 1.212), (70, 1.243), (88, 1.254))], .036, .009, SLING, .004, edge=lt(SLING, .10))
        strap(m, TC, [(s * q, y) for q, y in ((92, 1.254), (114, 1.238), (130, 1.200), (142, 1.140))], .036, .009, SLING, .004, edge=lt(SLING, .10))
        m = soft.bevel(m, .003, 60, .15)
        soft.buckle(m, TC, s * 47, 1.176, .044, 1.0, IRON, .014)
        S.add(m)
    # what is on the back
    soft.knapsack(S, (0, 1.078, -.176), (.232, .192, .112), OLIVE3, lt(OLIVE3, .06), CREAM3, bw, STRAP)
    soft.bedroll(S, (0, .916, -.182), .064, .142, ROLL, STRAP, bw)
    wander.lamp(S, hook, .56)
    # hood, lapels, gaiter, the two ends of the scarf
    cw = lambda p: nw(("chest", .86), ("neck", .14))
    soft.hood(S, [(.074, 1.312, .016, 1.318, -.070), (.108, 1.326, .004, 1.362, -.112), (.136, 1.296, -.026, 1.318, -.166), (.124, 1.284, -.034, 1.292, -.150), (.138, 1.262, -.046, 1.246, -.178), (.104, 1.232, -.070, 1.186, -.128)], RUST3, cw)
    for s in (1, -1):
        fz = lambda x, y, l: [x * s, y, TC.front(x * s, y)[0][2] + l]
        I = [[.066 * s, 1.334, .022], [.052 * s, 1.288, .070], fz(.004, 1.200, .008)]
        O_ = [[.112 * s, 1.318, .014], fz(.112, 1.262, .034), fz(.016, 1.186, .010)]
        M_ = [(np.array(i) * .5 + np.array(o) * .5) + [0, .004, .010] for i, o in zip(I, O_)]
        g = np.array([[i, q, o] for i, q, o in zip(I, M_, O_)], float)
        m = Sculpt()
        m.sheet(g if s > 0 else g[:, ::-1], CREAM3, .012, inner=RUST3, ref=(0, 1.0, 0), w=cw, top=True, edge=lt(RUST3, .05))
        S.add(soft.grade(soft.bevel(m, .004, 60, .10), .90, 1.05))
    gaiter(S, [(1.215, .052), (1.250, .076), (1.290, .080), (1.322, .068), (1.314, .056)], SLATEC)
    soft.ribbon(S, a, (.062, .104, .132, .146, .152), SLATEC, PALE3, [(0, .8, -1), (.4, .3, -1), (.65, 0, -1), (.15, 0, -1), (-.35, 0, -1)], 3)
    soft.ribbon(S, b, (.045, .066, .080, .092, .098), dk(SLATEC, .08), PALE3, [(0, .8, -1), (.1, .3, -1), (-.3, 0, -1), (.2, 0, -1), (.5, 0, -1)], 6, 10, .016, motif=False)
    # legs
    soft.trousers(S, rig, [(.755, .088, .094), (.625, .088, .098), (.524, .068, .076, -.002), (.455, .089, .104, .004, .5, .006), (.385, .072, .080, 0, .5, .004), (.345, .054, .058), (.320, .050, .054)], SLATEC, (.63, .90, .112, .094, .094), KC)
    soft.boots(S, rig, .285, .056, BOOTC, .062, .112, .034, cuffcol=CREAM3, cuff_h=.082, cuff_r=.076, strap_y=None)
    # arms
    for k in "lr":
        def arm(m):
            q = Sculpt()
            soft.loft(q, [(-.022, .024, .032), (.004, .038, .050), (.080, .056, .063), (.165, .066, .070), (.212, .057, .066, .002), (.262, .073, .078, .004, .5), (.325, .086, .090, .002, .5), (.360, .066, .070), (.372, .046, .050)], 8, RUST3, soft.arm_t(rig), -1, 0, 2.4, True, True)
            m.add(soft.grade(q, .84, 1.05))
            soft.cuff(m, soft.arm_t(rig), .346, .420, .074, .081, CREAM3, .016)
            soft.mitt(m, rig, 1.18, SLATEC_D)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "scout", neck=.043)
    hair.kira3(S, hd, o, H, (kb, kc))
    st = dict(hold="one", glider=1, tempo=1.0, stance={"h.y": -.016}, gait=dict(run=dict(arm=(0, 46), elbow=(70, 20)), sprint=dict(lean=18)), gaze=2)
    return (*shrunk(rig, S, .965), st)


# ================================================================== ELI, cartographer
TEAL3, TAWNY3, GLOVE3, PAPER3, UMBER3 = lin("#42565A"), lin("#87503F"), lin("#3A2F2F"), lin("#B9A585"), lin("#57483F")


def tracker():
    sc = [(.098, 1.492, -.086), (.176, 1.372, -.172), (.202, 1.100, -.246), (.224, .800, -.222), (.198, .505, -.286)]
    sb = [(.034, 1.500, -.112), (.074, 1.418, -.246), (.080, 1.220, -.326), (.108, 1.025, -.326), (.092, .835, -.366)]
    BELT, HEM = 1.112, .375
    plan = wander.skirt_plan(BELT, polar([(0, .106), (90, .130), (180, .106), (270, .130)]), (.430, .385, .345), (.232, .232, .258), .075, 9)
    kb = dict(name="hair_b", parent="head", cloth="hair", joints=[(.046, 1.705, -.090), (.052, 1.668, -.096), (.057, 1.634, -.100)], tip=(.061, 1.598, -.101), k=60.0, hits=())
    kc = dict(name="hair_c", parent="head", cloth="hair", joints=[(-.050, 1.705, -.088), (-.058, 1.668, -.094), (-.064, 1.634, -.098)], tip=(-.070, 1.598, -.099), k=60.0, hits=())
    hook = np.array([-.150, 1.170, -.248])
    a, b, tr = chains(plan, sc, sb, hook, .60, (kb, kc))
    pk = [((-.055, 1.262, -.186), (.050, 1.262, -.186), .076), ((-.055, 1.160, -.186), (.050, 1.160, -.186), .076), ((-.110, 1.044, -.188), (.085, 1.044, -.188), .062)]
    d = dims(.085, .420, .440, .088, 1.015, 1.185, 1.505, 1.637, .156, 1.425, .268, .248, 12, (-.066, .088, .166, .012), (0, 1.235, -.112), sc, BELT, HEM, .235, .135, coat_open=1, twist=1, hand_s=1.14,
             calm=.30, scarf_sim=dict(k=7.0, k2=5.0, damp=2.6, grav=9.8, drag=.9, quad=.30, flut=1.1),
             hair_1=(0, 1.700, -.095), hair_2=(0, 1.655, -.125), hair_tip=(0, 1.590, -.140), pack=pk, trails=tr, thigh_r=.090, shin_r=.075)
    rig = Human(d)
    S = Sculpt()
    S.people = S.soft = True
    bw = {"chest": .80, "spine": .20}
    gw = soft.coat_w(rig, garment_w(rig, BELT - .03, HEM, split=True), BELT)
    T = Sculpt()
    soft.torso(T, [(1.075, .124, .104, .102), (1.130, .122, .100, .098), (1.170, .136, .112, .112), (1.270, .150, .116, .120), (1.375, .142, .100, .112), (1.440, .096, .076, .092), (1.490, .062, .056, .064)], TEAL3, gw, 10)
    soft.yoke(T, rig, TEAL3, [(.046, 1.508, 1.380, .072, .088), (.102, 1.480, 1.320, .084, .092), (.160, 1.458, 1.280, .082, .086), (.222, 1.400, 1.278, .078, .082)], th=.012)
    soft.grade(T, .88, 1.06)
    TC = Cast(T)
    K = soft.tails(S, plan, TEAL3, CREAM3, dk(TEAL3, .50), gw, .032, front=.036)
    KC = Cast(K)
    # tunic and shirt in the open front
    fz = lambda x, y, l: [x, y, TC.front(x, y)[0][2] + l]
    m = Sculpt()
    X_ = (-.046, 0, .046)
    m.sheet(np.array([[fz(x, y, .005) for x in X_] for y in (1.330, 1.230, 1.140)]), UMBER3, .006, ref=(0, 1.2, 0), w=on(TC))
    m.sheet(np.array([[fz(x * k, y, .004) for x in X_] for y, k in ((1.480, 1.25), (1.410, 1.2), (1.325, 1.0))]), SLATEC_D, .006, ref=(0, 1.2, 0), w=on(TC))
    S.add(soft.grade(m, .88, 1.05))
    m = Sculpt()
    m.sheet(skirt(BELT, .098, .720, .150, range(-60, 61, 30), 3, 0.0, 6), UMBER3, .009, w=garment_w(rig, BELT - .03, .62), edge=lt(UMBER3, .10))
    S.add(soft.grade(m, .80, 1.04))
    S.add(T)
    # lapels: broad at the collar, a hand's breadth down to the belt
    cw = lambda p: nw(("chest", .86), ("neck", .14))
    lw = lambda p: wmix(on(TC)(p), cw(p), float(xf.sm(1.40, 1.47, p[1])))
    for s in (1, -1):
        I = [[.070 * s, 1.530, .012], [.056 * s, 1.478, .058], fz(.040 * s, 1.390, .012), fz(.030 * s, 1.270, .011), fz(.026 * s, 1.140, .010)]
        O_ = [[.122 * s, 1.512, .002], fz(.118 * s, 1.450, .026), fz(.092 * s, 1.370, .016), fz(.070 * s, 1.260, .012), fz(.062 * s, 1.140, .010)]
        g = np.array([[i, (np.array(i) + o) / 2 + [0, .002, .006], o] for i, o in zip(I, O_)], float)
        m = Sculpt()
        m.sheet(g if s > 0 else g[:, ::-1], CREAM3, .011, inner=TEAL3, ref=(0, 1.0, 0), w=lw, top=True, edge=lt(CREAM3, .06))
        S.add(soft.grade(soft.bevel(m, .004, 60, .08), .86, 1.05))
    # the collar of the coat lies back over the shoulders
    soft.hood(S, [(.078, 1.522, .010, 1.530, -.074), (.116, 1.528, -.004, 1.556, -.116), (.138, 1.492, -.030, 1.500, -.156), (.128, 1.470, -.040, 1.462, -.142)], TEAL3, cw, lining=CREAM3)
    soft.girdle(S, TC, BELT, .054, SLING, IRON, .060, 4)
    # one strap across the chest for the maps, and the two of the pack
    m = Sculpt()
    strap(m, TC, [(-52, 1.462), (-38, 1.420), (-22, 1.360), (-2, 1.290), (20, 1.225), (44, 1.170), (66, 1.140)], .034, .008, lin("#4E3C33"), .017, edge=lin("#5E4A3F"))
    S.add(soft.bevel(m, .003, 60, .15))
    for s in (1, -1):
        m = Sculpt()
        strap(m, TC, [(s * q, y) for q, y in ((60, 1.150), (54, 1.210), (50, 1.290), (56, 1.375), (70, 1.432), (88, 1.450))], .034, .009, SLING, .006, edge=lt(SLING, .10))
        strap(m, TC, [(s * q, y) for q, y in ((92, 1.450), (114, 1.430), (130, 1.390), (142, 1.320))], .034, .009, SLING, .004, edge=lt(SLING, .10))
        m = soft.bevel(m, .003, 60, .15)
        soft.buckle(m, TC, s * 53, 1.330, .042, 1.0, IRON, .016)
        S.add(m)
    # the bag at his right hip with two maps in it
    hp = {"hips": .84, "coat_r_1": .16}
    m = Sculpt()
    strap(m, KC, [(-24, 1.085), (-27, 1.045), (-30, 1.000)], .026, .006, SLING, .012, edge=lt(SLING, .10))
    S.add(soft.bevel(m, .003, 60))
    c, n, _ = KC.ring(-34, .960)
    for dx, dz, q in ((-.030, .006, 5), (.030, .018, -8)):
        t = xf.unit([math.sin(math.radians(q)), math.cos(math.radians(q)), .10])
        p0 = c + np.array([dx * .64, -.01, dx * .77]) + n * (.040 + dz * .3)
        soft.roll(S, p0, p0 + t * .165, .024, hp, PAPER3)
    soft.belt_bag(S, KC, -34, .930, (.132, .168, .066), BAG, IRON, hp, 4)
    # pack, two long map cases down its right side, bedroll, lantern
    soft.knapsack(S, (0, 1.225, -.184), (.248, .224, .118), lin("#5E5140"), lin("#6A5C48"), CREAM3, bw, STRAP)
    for x, z, y0, l, q in ((.158, -.196, 1.085, .400, -4), (.186, -.156, 1.105, .330, -8)):
        t = xf.unit([-math.sin(math.radians(q)), math.cos(math.radians(q)), -.04])
        soft.roll(S, np.array([x, y0, z]), np.array([x, y0, z]) + t * l, .0245, bw, PAPER3)
    soft.soft(S, lambda m: m.block((.166, 1.200, -.180), (.105, .024, .110), STRAP, xf.ry(-20), w=bw), .004)
    soft.bedroll(S, (0, 1.044, -.188), .062, .148, ROLL, STRAP, bw)
    wander.lamp(S, hook, .60)
    # the scarf: two turns, one end on the chest, two behind
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    soft.wrap(S, [(1.490, 1.572, .142, .112, .026, 0), (1.540, 1.602, .122, .102, .012, .4)], TAWNY3, nk)
    soft.hang(S, TC, -.056, (1.500, 1.420, 1.345, 1.290), (.084, .094, .100, .104), TAWNY3, .016, lean=-.006, z0=.088)
    soft.ribbon(S, a, (.066, .108, .136, .150, .156), TAWNY3, CREAM3, [(0, .8, -1), (.4, .3, -1), (.65, 0, -1), (.15, 0, -1), (-.35, 0, -1)], 3, 13)
    soft.ribbon(S, b, (.052, .078, .094, .104, .108), dk(TAWNY3, .10), CREAM3, [(0, .8, -1), (.1, .3, -1), (-.3, 0, -1), (.2, 0, -1), (.5, 0, -1)], 6, 10, .016, motif=False)
    soft.trousers(S, rig, [(.900, .088, .094), (.740, .086, .095), (.590, .070, .078, -.002), (.500, .080, .096, .004, .5, .002), (.420, .070, .080, 0, .5, .001), (.372, .056, .060), (.335, .050, .054)], UMBER3, (.76, 1.06, .112, .092, .094), KC)
    soft.boots(S, rig, .292, .056, BOOTC, .062, .112, .034, cuffcol=CREAM3, cuff_h=.080, cuff_r=.076)
    for k in "lr":
        def arm(m):
            q = Sculpt()
            soft.loft(q, [(-.030, .028, .036), (-.006, .050, .060), (.095, .058, .066), (.195, .063, .069), (.250, .055, .064, .002), (.305, .070, .076, .004, .5), (.385, .079, .084, .002, .5), (.424, .060, .064), (.436, .044, .048)], 8, TEAL3, soft.arm_t(rig), -1, 0, 2.4, True, True)
            m.add(soft.grade(q, .82, 1.05))
            soft.cuff(m, soft.arm_t(rig), .406, .488, .070, .078, CREAM3, .015)
            soft.mitt(m, rig, 1.14, GLOVE3)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "tracker", neck=.045)
    hair.eli3(S, hd, o, H, (kb, kc))
    st = dict(hold="one", glider=1, tempo=1.10, stance={"h.y": -.006, "aB.abd": 8, "head.pitch": 0}, idle={"h.x": -.065, "h.roll": -4, "aR.ik": 0, "aL.elbow": 22, "aL.swing": 2, "fL.x": .05, "fL.z": .09, "head.yaw": 3},
              gait=dict(walk=dict(roll=3.5, arm=(0, 28), bob=.024), run=dict(arm=(2, 44), lean=9), sprint=dict(lean=16, arm=(4, 60))))
    return rig, S, st


# ================================================================== BODEN, mechanic
OCHRE3, NAVY3, NAVY3_D, TAUPE3, STEEL3 = lin("#86683D"), lin("#40454F"), lin("#383C46"), lin("#85786A"), lin("#8F8C88")


def courier():
    sc = [(.150, 1.522, -.140), (.226, 1.436, -.262), (.262, 1.130, -.352), (.290, .800, -.322), (.262, .470, -.392)]
    sb = [(.062, 1.532, -.192), (.104, 1.446, -.318), (.112, 1.230, -.402), (.144, 1.010, -.400), (.124, .800, -.446)]
    BELT, HEM = 1.110, .690
    plan = wander.skirt_plan(BELT, polar([(0, .172), (90, .206), (180, .172), (270, .206)]), (.675, .665, .640), (.258, .278, .272), .062, 11)
    hook = np.array([-.222, 1.150, -.352])
    a, b, tr = chains(plan, sc, sb, hook, .70)
    pk = [((-.100, 1.260, -.268), (.095, 1.260, -.268), .102), ((-.100, 1.165, -.268), (.095, 1.165, -.268), .102), ((-.140, 1.392, -.284), (.120, 1.392, -.284), .080)]
    d = dims(.092, .393, .425, .122, .985, 1.165, 1.485, 1.624, .232, 1.412, .268, .250, 17, (-.080, .102, .188, .014), (0, 1.215, -.160), sc, BELT, HEM, .285, .19, coat_open=1, twist=1,
             calm=.30, scarf_sim=dict(k=26.0, k2=60.0, damp=5.0, grav=9.8, drag=.8, flut=.15), grip=.085, hand_s=1.60, pack=pk, trails=tr, thigh_r=.130, shin_r=.105)
    rig = Human(d)
    S = Sculpt()
    S.people = S.soft = True
    bw = {"chest": .80, "spine": .20}
    gw = soft.coat_w(rig, garment_w(rig, BELT - .03, HEM, split=True), BELT)
    T = Sculpt()
    soft.torso(T, [(1.055, .202, .168, .166), (1.120, .200, .164, .162), (1.170, .226, .190, .180), (1.285, .250, .204, .192), (1.390, .228, .172, .182), (1.455, .158, .122, .142), (1.505, .098, .086, .096)], OCHRE3, gw, 10)
    soft.yoke(T, rig, OCHRE3, [(.070, 1.522, 1.360, .118, .132), (.155, 1.496, 1.270, .140, .146), (.236, 1.458, 1.205, .132, .136), (.306, 1.394, 1.205, .118, .122)], th=.016)
    soft.grade(T, .88, 1.06)
    TC = Cast(T)
    K = soft.tails(S, plan, OCHRE3, lin("#B59A6C"), dk(OCHRE3, .50), gw, .030, th=.014)
    KC = Cast(K)
    m = Sculpt()
    m.sheet(skirt(BELT, .160, .735, .200, range(-60, 61, 30), 3, 0.0, 6), NAVY3_D, .010, w=garment_w(rig, BELT - .03, .64))
    S.add(soft.grade(m, .80, 1.0))
    fz = lambda x, y, l: [x, y, TC.front(x, y)[0][2] + l]
    m = Sculpt()          # the dark jersey in the open neck
    m.sheet(np.array([[fz(x * k, y, .004) for x in (-.070, 0, .070)] for y, k in ((1.490, 1.0), (1.400, .85), (1.290, .12))]), NAVY3_D, .006, ref=(0, 1.2, 0), w=on(TC))
    S.add(m)
    m = Sculpt()
    strap(m, TC, line((3, 1.290), (3, 1.150), 5), .046, .006, OCHRE3, .002, edge=lt(OCHRE3, .10))
    S.add(soft.grade(soft.bevel(m, .003, 60, .12), .92, 1.05))
    p, n, w = TC.ring(3, 1.255, .012)
    soft.soft(S, lambda m: m.block(p, (.018, .018, .008), dk(OLDBRASS, .2), xf.ry(3), w=w), .003)
    soft.girdle(S, TC, BELT, .082, SLING, STEEL3, .086, 2, .008, keeper=-20)
    hp = {"hips": .84, "coat_r_1": .16}
    m = Sculpt()
    strap(m, KC, [(-16, 1.070), (-20, 1.040), (-24, 1.000)], .032, .007, SLING, .014, edge=lt(SLING, .10))
    S.add(soft.bevel(m, .003, 60))
    # his spanner stands in the pouch on the right hip
    c, n, _ = KC.ring(-37, 1.00)
    soft.soft(S, lambda m: spanner(m, c + n * .050 + [-.012, .185, 0], .30, hp, STEEL3, xf.ry(-37) @ xf.rz(4), ring=False), .0025, 45, .20)
    soft.belt_bag(S, KC, -37, .935, (.170, .160, .074), lin("#58463D"), STEEL3, hp, 4, .010)
    soft.belt_bag(S, KC, 118, 1.075, (.085, .110, .050), SLING, STEEL3, {"hips": .9, "spine": .1}, 0, .010)
    S.add(T)
    for s in (1, -1):
        m = Sculpt()
        strap(m, TC, [(s * q, y) for q, y in ((41, 1.150), (39, 1.215), (40, 1.300), (47, 1.390), (66, 1.448), (88, 1.466))], .050, .011, SLING, .006, edge=lt(SLING, .10))
        strap(m, TC, [(s * q, y) for q, y in ((92, 1.466), (114, 1.448), (130, 1.400), (142, 1.300))], .050, .011, SLING, .004, edge=lt(SLING, .10))
        m = soft.bevel(m, .004, 60, .15)
        soft.buckle(m, TC, s * 42, 1.345, .064, 1.0, STEEL3, .018)
        S.add(m)
    # pack with the bedroll on top, a spanner hanging under it, the lantern
    soft.knapsack(S, (0, 1.205, -.268), (.366, .236, .170), OLIVE3, lt(OLIVE3, .05), CREAM3, bw, STRAP)
    soft.bedroll(S, (0, 1.392, -.284), .078, .196, ROLL, STRAP, bw)
    soft.soft(S, lambda m: spanner(m, (.020, 1.115, -.352), .205, bw, STEEL3), .0025, 45, .20)
    wander.lamp(S, hook, .70)
    # the hood lies wide over the shoulders; the collar opens in front
    cw = lambda p: nw(("chest", .86), ("neck", .14))
    soft.hood(S, [(.112, 1.548, .022, 1.556, -.088), (.172, 1.572, .000, 1.622, -.160), (.222, 1.528, -.040, 1.566, -.246), (.206, 1.508, -.052, 1.528, -.226), (.224, 1.474, -.072, 1.462, -.262), (.164, 1.430, -.110, 1.384, -.196)], OCHRE3, cw, .020)
    for s in (1, -1):
        I = [[.106 * s, 1.576, .034], [.088 * s, 1.512, .104], fz(.006 * s, 1.302, .010)]
        O_ = [[.176 * s, 1.556, .016], fz(.176 * s, 1.462, .048), fz(.026 * s, 1.276, .012)]
        g = np.array([[i, (np.array(i) + o) / 2 + [0, .004, .012], o] for i, o in zip(I, O_)], float)
        m = Sculpt()
        m.sheet(g if s > 0 else g[:, ::-1], lt(OCHRE3, .10), .015, inner=OCHRE3, ref=(0, 1.0, 0), w=cw, top=True, edge=lt(OCHRE3, .14))
        S.add(soft.grade(soft.bevel(m, .005, 60, .10), .88, 1.05))
    gaiter(S, [(1.420, .082), (1.462, .124), (1.525, .130), (1.584, .108), (1.572, .090)], NAVY3, tilt=.22)
    soft.ribbon(S, a, (.072, .120, .150, .166, .172), NAVY3, PALE3, [(0, .8, -1), (.4, .3, -1), (.65, 0, -1), (.15, 0, -1), (-.35, 0, -1)], 3, 13)
    soft.ribbon(S, b, (.058, .086, .104, .114, .118), dk(NAVY3, .08), PALE3, [(0, .8, -1), (.1, .3, -1), (-.3, 0, -1), (.2, 0, -1), (.5, 0, -1)], 6, 10, .018, motif=False)
    # work trousers with a pocket on each thigh
    soft.trousers(S, rig, [(.870, .122, .130), (.710, .122, .134), (.578, .098, .110, -.002), (.486, .114, .140, .004, .5, .010), (.398, .102, .118, 0, .5, .006), (.352, .080, .086), (.325, .072, .078)], NAVY3_D, (.725, 1.05, .180, .138, .142), KC)
    lw = leg_w(rig)
    for s in (1, -1):
        m = Sculpt()
        x = s * (rig.d["hipx"] + .122)
        m.block((x, .640, .006), (.026, .110, .105), NAVY3_D, xf.rz(s * 4))
        m.block((x + s * .004, .682, .006), (.030, .038, .112), lt(NAVY3_D, .05), xf.rz(s * 4))
        S.add(soft.grade(soft.bevel(m, .005, 40, .12), .86, 1.04), w=lw)
    soft.boots(S, rig, .278, .078, BOOTC, .088, .130, .046, rows=2, cuffcol=TAUPE3, cuff_h=.100, cuff_r=.106)
    for k in "lr":
        def arm(m):
            aw = soft.arm_t(rig)
            q = Sculpt()
            soft.loft(q, [(-.036, .040, .050), (-.008, .078, .088), (.095, .096, .106), (.180, .104, .112), (.228, .092, .102, .002), (.270, .100, .108, .003, .5), (.320, .090, .096, 0, .5), (.345, .076, .082)], 8, OCHRE3, aw, -1, 0, 2.4, True, True)
            q.block((.098, -.120, .004), (.016, .105, .078), OCHRE3, xf.rz(3), w=aw)
            m.add(soft.grade(q, .84, 1.05))
            q = Sculpt()
            soft.loft(q, [(.340, .068, .074), (.420, .074, .080), (.500, .066, .072)], 8, NAVY3_D, aw, -1, 0, 2.4, True, True)
            m.add(soft.grade(q, .88, 1.0))
            soft.cuff(m, aw, .290, .390, .114, .122, lt(OCHRE3, .05), .020, bev=.008)
            soft.cuff(m, aw, .446, .512, .083, .086, NAVY3, .014)
            soft.mitt(m, rig, 1.62, GLOVE3, long=.050)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.player_head(S, rig, "courier", neck=.080)
    hair.boden3(S, hd, o, H)
    st = dict(hold="one", glider=1, tempo=1.12, heavy=1.0, leg_r=.08, stance={"fB.x": .07, "aB.abd": 19, "h.y": -.014, "aB.twist": 4}, idle={"aL.abd": 22, "aR.abd": 19, "h.x": -.055, "fL.x": .10, "fL.z": .06},
              gait=dict(walk=dict(sway=.055, roll=5, abd=21, arm=(3, 22), track=.25, bob=.030, hcross=2), run=dict(abd=24, roll=6, sway=.04, track=.35, arm=(6, 34), hcross=6, lean=10, elbow=(66, 20)),
                        sprint=dict(abd=24, roll=6, sway=.03, track=.4, arm=(8, 48), hcross=8, lean=17, elbow=(74, 22))),
              aim={"gun.x": -.30, "gun.z": .90, "gun.y": .20})
    return rig, S, st
