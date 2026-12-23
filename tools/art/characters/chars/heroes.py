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


# ================================================================== KIRA, scout
def scout():
    sc = [(.070, 1.302, -.100), (.134, 1.200, -.186), (.176, .980, -.220), (.194, .745, -.232), (.204, .520, -.242)]
    sb = [(.030, 1.310, -.124), (.060, 1.238, -.244), (.072, 1.075, -.312), (.078, .905, -.334), (.082, .740, -.346)]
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
    mk = lambda c, wd, col, seed, rows: soft.soft(S, lambda m: wander.streamer(m, c, wd, col, PALE3, [(0, .8, -1), (.1, .3, -1), (.1, 0, -1), (.1, 0, -1), (.1, 0, -1)], .080, seed=seed, rows=rows, ripple=.008, lift=.006), .003, 70, .10, .84, 1.06, (SLATEC, lt(SLATEC, .22)))
    mk(a, (.060, .100, .135, .158, .170), SLATEC, 3, 9)
    mk(b, (.050, .072, .090, .102, .106), dk(SLATEC, .08), 6, 8)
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
    return rig, S, st
