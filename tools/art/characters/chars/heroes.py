"""The four who play, third generation: the figures of docs/concept/expedition-cast.jpg in few, large, calm planes with softened edges, wearing what
docs/04e asks for behind them (pack, bedroll, lantern, a scarf that streams, a coat in tails)."""
import math
import numpy as np
from . import xf
from .rig import Human
from .parts import *
from .kit import *
from . import heads, hair, cloth, wander, soft, form
from .form import sh, tube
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
    """1.50 m, short and quick. Heights and widths are read off turnaround-expedition.jpg at 4.63 mm a pixel."""
    COAT, HOOD, TRIM, KNIT, TRO, LEATH = sh("#B4654E"), sh("#A65C46"), sh("#DCC1A5"), sh("#585656"), sh("#605D60"), sh("#584339")
    POU, PACK, LID, ROLLC, GLO, BOO, WOOL = sh("#735B4C"), sh("#6E5C4A"), sh("#9E8263"), sh("#CDBAA6"), sh("#5C5250"), sh("#71594A"), sh("#DABF9F")
    BUCK = sh("#9C8B78")
    BELT = .906
    sk = form.Skirt(BELT, lambda a: float(np.interp(abs(a), [0, 60, 120, 180], [.617, .612, .600, .594])),
                    [(.92, .110), (.875, .124), (.845, .148), (.772, .168), (.70, .172), (.60, .180)], [(.92, .101), (.875, .121), (.825, .146), (.772, .160), (.697, .179), (.60, .189)],
                    [(.92, -.076), (.86, -.090), (.80, -.108), (.70, -.137), (.60, -.152)], lambda y: (-.6, .6), pw=2.7)
    # no scarf on the sheet: both chains stay, without cloth
    sc = [(.070, 1.150, -.095), (.125, 1.075, -.160), (.145, .900, -.215), (.158, .700, -.205), (.140, .520, -.250)]
    sb = [(.030, 1.160, -.120), (.055, 1.085, -.225), (.062, .945, -.285), (.085, .800, -.290), (.072, .660, -.320)]
    kb = dict(name="hair_b", parent="head", cloth="hair", joints=[(.060, 1.268, -.068), (.068, 1.244, -.080), (.076, 1.224, -.096)], tip=(.086, 1.204, -.108), k=60.0, hits=())
    kc = dict(name="hair_c", parent="head", cloth="hair", joints=[(-.060, 1.268, -.066), (-.069, 1.244, -.078), (-.078, 1.224, -.094)], tip=(-.088, 1.204, -.106), k=56.0, hits=())
    a, b, tr = idle_chains(sc, sb, np.array([-.130, .925, -.215]), (kb, kc))
    pk = [((-.060, 1.000, -.140), (.060, 1.000, -.140), .066), ((-.060, .915, -.140), (.060, .915, -.140), .066), ((-.090, .810, -.162), (.090, .810, -.162), .062)]
    d = dims(.075, .296, .330, .099, .800, .945, 1.165, 1.235, .126, 1.082, .200, .183, 21, (-.066, .086, .178, .012), (.0, .900, -.145), sc, BELT, .60, .190, .120, coat_open=1, twist=1, hand_s=1.10, headz=.024,
             calm=.30, hair_1=(0, 1.300, -.070), hair_2=(0, 1.260, -.095), hair_tip=(0, 1.200, -.125), hair_sim=dict(k=90.0, k2=40.0, damp=5.0, grav=9.8, drag=2.0, flut=.5),
             crown_1=(0, 1.425, -.066), crown_tip=(0, 1.445, -.120), pack=pk, trails=sk.trails() + tr, thigh_r=.085, shin_r=.080)
    rig = Human(d)
    S = Sculpt()
    S.people = S.soft = True
    bw = {"chest": .80, "spine": .20}
    gw = soft.coat_w(rig, garment_w(rig, BELT - .03, .60, split=True), BELT)
    # ---------------- coat: bloused over the belt, short skirt, closed in front
    T = Sculpt()
    tube(T, [(.872, -.108, .108, -.074, .115), (.906, -.108, .108, -.074, .117), (.946, -.133, .133, -.084, .134), (1.015, -.136, .136, -.090, .143), (1.066, -.128, .128, -.088, .130, 0, .16), (1.098, -.104, .104, -.080, .108, 0, .52), (1.112, -.078, .078, -.066, .090, 0, .62)], COAT, gw, 14, True, True)
    soft.yoke(T, rig, COAT, [(.040, 1.140, 1.050, .066, .080), (.085, 1.132, 1.005, .086, .090), (.122, 1.116, .980, .086, .086), (.152, 1.088, 1.000, .064, .066)], n=10, th=.008)
    soft.grade(form.planes(T, .05, 4, .3, .5, 0, .4), .92, 1.05)
    TC = Cast(T)
    K = sk.cloth(gw, COAT, TRIM, dk(COAT, .45), facing=None, band=.034, th=.013, folds=.004)
    S.add(K)
    KC = Cast(K)
    m = Sculpt()          # what shows when the coat flies open
    m.sheet(np.array([[[math.sin(math.radians(q)) * .112, y, .016 + math.cos(math.radians(q)) * .100] for q in range(-64, 65, 32)] for y in (.90, .78, .67)]), TRO, .008, ref=(0, .8, 0), w=garment_w(rig, BELT, .60))
    S.add(soft.grade(m, .80, 1.0))
    S.add(T)
    m = Sculpt()          # the closing: a seam with one button, the edge of a pocket
    strap(m, TC, line((2, 1.062), (2, .942), 4), .005, .002, dk(COAT, .42), .001)
    strap(m, KC, line((1, .868), (1, .625), 5), .005, .002, dk(COAT, .42), .002)
    S.add(m)
    p, n, w = TC.ring(4, 1.050, .006)
    soft.soft(S, lambda m: m.block(p, (.016, .016, .008), dk(COAT, .30), xf.ry(4), w=w), .002)
    m = Sculpt()          # a flat pocket: its stitched edge and the slanted opening
    strap(m, KC, line((33, .800), (34, .700), 4) + line((59, .700), (59, .790), 4), .004, .0015, dk(COAT, .20), .0008)
    strap(m, KC, line((31, .842), (57, .800), 4), .011, .004, lt(COAT, .10), .001)
    S.add(m)
    soft.girdle(S, TC, BELT, .062, LEATH, BUCK, .054, 5, .012, high=.052)
    m = Sculpt()
    strap(m, KC, [(-6, .872), (-15, .850), (-26, .826)], .028, .007, LEATH, .012, edge=lt(LEATH, .10))
    S.add(soft.bevel(m, .003, 60))
    soft.belt_bag(S, KC, -44, .762, (.112, .148, .046), POU, lt(POU, .25), {"hips": .84, "coat_r_1": .16}, 4, -.036)
    # ---------------- the pack on its two straps, the roll below it
    for s in (1, -1):
        m = Sculpt()
        strap(m, TC, [(s * q, y) for q, y in ((40, .935), (39, .985), (41, 1.045), (48, 1.086), (64, 1.106), (88, 1.112))], .036, .009, LEATH, .004, edge=lt(LEATH, .10))
        strap(m, TC, [(s * q, y) for q, y in ((92, 1.112), (114, 1.104), (132, 1.070), (143, 1.015))], .036, .009, LEATH, .004, edge=lt(LEATH, .10))
        m = soft.bevel(m, .003, 60, .15)
        soft.buckle(m, TC, s * 41, 1.040, .038, 1.0, BUCK, .015)
        S.add(m)
    soft.knapsack(S, (0, .958, -.142), (.226, .174, .104), PACK, LID, TRIM, bw, LEATH, pockets=False, xs=.25, flap=.16, taper=.46)
    soft.bedroll(S, (0, .803, -.166), .066, .118, ROLLC, LEATH, bw, n=10)
    # ---------------- turtleneck, and the hood that lies open round it: one ring of cloth, cream inside, hanging to a point behind
    nk = lambda p: nw(("chest", .4), ("neck", .6))
    form.scarf(S, [(1.176, 1.186, .042, .056, -.030), (1.194, 1.206, .054, .070, -.040), (1.178, 1.192, .068, .085, -.050), (1.140, 1.160, .072, .094, -.056), (1.040, 1.100, .066, .110, -.050)], KNIT, nk, tilt=(0, 0, .004, -.006, 0), lump=.003)
    cw = lambda p: nw(("chest", .88), ("neck", .12))
    form.cowl(S, [[(0, 1.046, .108), (0, 1.072, .127), (0, 1.060, .136), (0, 1.053, .135), (0, 1.044, .122)],
                  [(.028, 1.076, .094), (.034, 1.116, .108), (.060, 1.092, .131), (.066, 1.082, .128), (.060, 1.070, .110)],
                  [(.054, 1.116, .058), (.068, 1.162, .068), (.114, 1.138, .080), (.124, 1.124, .076), (.114, 1.100, .062)],
                  [(.056, 1.134, .004), (.070, 1.180, .008), (.112, 1.170, .006), (.128, 1.144, .000), (.118, 1.102, -.002)],
                  [(.050, 1.136, -.040), (.062, 1.180, -.046), (.098, 1.188, -.068), (.124, 1.140, -.082), (.106, 1.090, -.066)],
                  [(.032, 1.132, -.056), (.038, 1.170, -.070), (.062, 1.194, -.106), (.080, 1.134, -.131), (.060, 1.066, -.094)],
                  [(0, 1.130, -.060), (0, 1.166, -.076), (0, 1.194, -.117), (0, 1.126, -.140), (0, 1.050, -.096)]], HOOD, TRIM, cw)
    # ---------------- legs
    soft.trousers(S, rig, [(.640, .088, .096, .020, 0, -.013), (.555, .083, .097, .021, .5, -.015), (.478, .078, .089, .018, 0, -.017), (.425, .087, .099, .014, .5, -.004), (.388, .087, .097, .010, 0, .001), (.342, .068, .079, .004, .5, .002), (.300, .056, .064)], TRO, (.580, .860, .108, .108, .080), KC, 10, planes=.05)
    soft.boots(S, rig, .260, .0520, BOO, .065, .114, .030, sole=sh("#55483F"), lace=sh("#C4A486"), lace_w=.0085, lace_a=24, cuffcol=TRIM, cuff_h=.074, cuff_r=.073, cuff_d=1.14, cuff_th=.015, splay=.032, shaft_d=1.10)
    for k in "lr":
        def arm(m):
            q = Sculpt()
            soft.loft(q, [(-.026, .026, .040), (-.006, .042, .058), (.060, .050, .063), (.125, .052, .063), (.165, .056, .064, .000, .5, .003), (.186, .050, .058, .003, 0, .002), (.222, .060, .067, .004, .5, .005), (.264, .065, .069, .003, 0, .006), (.302, .059, .063, 0, .5, .003), (.328, .050, .054), (.342, .042, .045)], 10, COAT, soft.arm_t(rig), -1, 0, 2.3, True, True)
            form.planes(q, .055, 2, .4, 1.3, .055, .5)
            m.add(soft.grade(q, .90, 1.05))
            soft.cuff(m, soft.arm_t(rig), .316, .392, .054, .056, TRIM, .014, n=10, depth=1.12)
            soft.mitt(m, rig, 1.18, GLO, wrist=.034, flare=.038, long=.026, thumb=.010, lean=.06)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.head(S, rig, heads.KIRA, sh("#EFC09F"), sh("#D07F62"), sh("#4E3029"), sh("#55433A"), .240, neck=.040)
    hair.kira4(S, hd, o, H, (kb, kc), sh("#96452F"), WOOL, (0, 1.440, -.120), .055)
    # quick, short, bouncy: more steps for the same way, high knees, arms close and fast
    st = dict(hold="one", glider=1, shrug=20, tempo=1.0, stance={"h.y": -.014}, gaze=2,          # shrug: short arms reach up to the glider with the whole shoulder
              gait=dict(pace=.84, walk=dict(bob=.046, lift=(.16, .20, .04), arm=(2, 30), roll=4.5, hyaw=13), run=dict(arm=(0, 46), elbow=(74, 20), bob=-.092, lift=(.42, .42, .08), lean=8), sprint=dict(lean=17, bob=-.080)),
              free=dict(walk=dict(arm=(2, 36), elbow=(38, 18), cyaw=13), run=dict(arm=(-8, 50), elbow=(94, 18), cyaw=20, abd=15), sprint=dict(arm=(-6, 66), elbow=(98, 20), cyaw=22, abd=13)))
    return rig, S, st


# ================================================================== ELI, cartographer
TEAL3, TAWNY3, GLOVE3, PAPER3, UMBER3 = lin("#42565A"), lin("#87503F"), lin("#3A2F2F"), lin("#B9A585"), lin("#57483F")


def idle_chains(sc, sb, hook, hair_=(), **sim):
    """The chains that every one of the four has, whether the sheet gives them cloth to carry or not: the game and the clips count on the bones."""
    a = dict(name="scarf", parent="chest", cloth="scarf", own=True, joints=sc[:4], tip=sc[4], **sim)
    b = dict(name="scarf_b", parent="chest", cloth="scarf", joints=sb[:4], tip=sb[4], k=8.0)
    return a, b, [a, b] + list(hair_) + [wander.lamp_trail(hook, .56)]


def tracker():
    """1.74 m, an even athletic build. All heights and widths are read off turnaround-expedition.jpg at 5.27 mm a pixel."""
    COAT, TRIM, RUST, TUN, TRO = sh("#5E6C70"), sh("#DCC2A6"), sh("#B86A4E"), sh("#7F6B61"), sh("#6E594C")
    LEATH, SAT, POU, PAP, GLO, BOO, SHIRT = sh("#5E4C42"), sh("#907658"), sh("#6E5848"), sh("#EED4B4"), sh("#665957"), sh("#7E6655"), sh("#526066")
    BELT = 1.043
    sk = form.Skirt(BELT, lambda a: float(np.interp(a, [-180, -135, -90, -60, -30, -5, 26, 60, 90, 135, 180], [.350, .378, .432, .462, .515, .590, .488, .456, .432, .378, .350])),
                    [(1.05, .122), (.94, .158), (.85, .186), (.766, .204), (.679, .226), (.592, .246), (.505, .272), (.43, .289), (.37, .300)],
                    [(1.05, .108), (.94, .142), (.81, .162), (.635, .186), (.50, .196), (.37, .198)], [(1.05, -.086), (.90, -.106), (.70, -.134), (.592, -.150), (.505, -.168), (.418, -.186), (.37, -.192)],
                    lambda y: (float(np.interp(y, [.58, 1.05], [-5, -7])), float(np.interp(y, [.48, .80, 1.05], [27, 21, 14]))), pw=3.0)
    # the end behind hangs over his right shoulder blade; the second chain has no cloth on the sheet
    sc = [(-.074, 1.395, -.128), (-.092, 1.335, -.146), (-.102, 1.270, -.146), (-.110, 1.205, -.140)]
    sc.append((-.114, 1.140, -.136))
    sb = [(.030, 1.400, -.110), (.074, 1.318, -.190), (.080, 1.120, -.230), (.090, .940, -.240), (.092, .780, -.260)]
    kb = dict(name="hair_b", parent="head", cloth="hair", joints=[(.040, 1.580, -.070), (.046, 1.552, -.072), (.050, 1.530, -.072)], tip=(.054, 1.506, -.070), k=60.0, hits=())
    kc = dict(name="hair_c", parent="head", cloth="hair", joints=[(-.044, 1.580, -.068), (-.050, 1.552, -.070), (-.055, 1.530, -.070)], tip=(-.060, 1.506, -.068), k=60.0, hits=())
    a, b, tr = idle_chains(sc, sb, np.array([-.150, 1.050, -.190]), (kb, kc), k=5.0, k2=3.0, drag=1.2, quad=1.1, flut=.8)
    d = dims(.082, .360, .412, .110, .925, 1.090, 1.385, 1.496, .150, 1.332, .260, .240, 15.5, (-.076, .098, .204, .012), (0, 1.160, -.118), sc, BELT, .40, .250, .130, coat_open=1, twist=1, hand_s=1.18, headz=.021,
             calm=.30, scarf_sim=dict(k=9.0, k2=5.0, damp=2.6, grav=9.8, drag=1.0, quad=1.5, flut=.9),
             hair_1=(0, 1.585, -.070), hair_2=(0, 1.545, -.085), hair_tip=(0, 1.500, -.090), trails=sk.trails() + tr, thigh_r=.088, shin_r=.078)
    rig = Human(d)
    S = Sculpt()
    S.people = S.soft = True
    gw = soft.coat_w(rig, garment_w(rig, BELT - .03, .40, split=True), BELT)
    # ---------------- coat
    BRASS = sh("#A48A62")
    T = Sculpt()
    tube(T, [(1.005, -.120, .120, -.084, .104), (BELT, -.119, .119, -.084, .106), (1.085, -.136, .136, -.092, .114), (1.180, -.150, .150, -.100, .122), (1.290, -.150, .150, -.106, .118), (1.365, -.118, .118, -.096, .100), (1.415, -.082, .082, -.076, .074), (1.440, -.062, .062, -.064, .058)], COAT, gw, 14, True, True)
    soft.yoke(T, rig, COAT, [(.046, 1.430, 1.320, .078, .092), (.100, 1.420, 1.240, .098, .102), (.150, 1.397, 1.215, .092, .096), (.184, 1.366, 1.226, .084, .090), (.222, 1.322, 1.238, .084, .090)], n=10, th=.010)
    soft.grade(form.planes(T, .045, 4, .6, .5, 0, .4), .92, 1.05)
    TC = Cast(T)
    K = sk.cloth(gw, COAT, TRIM, dk(COAT, .40), vent=.60, facing=(.046, None), band=.036)
    S.add(K)
    KC = Cast(K)
    fz = lambda x, y, l: [x, y, TC.front(x, y)[0][2] + l]
    m = Sculpt()          # shirt, then the tunic: down to the belt and on under it
    m.sheet(np.array([[fz(x, y, .004) for x in (-.080, -.03, .03, .080)] for y in (1.425, 1.350, 1.240)]), SHIRT, .006, ref=(0, 1.2, 0), w=on(TC))
    m.sheet(np.array([[fz(x, y, .005) for x in (-.012, .018, .050)] for y in (1.250, 1.150, 1.040)]), TUN, .006, ref=(0, 1.2, 0), w=on(TC))
    S.add(soft.grade(m, .92, 1.04))
    m = Sculpt()
    fzs = lambda t: (.100 + .050 * t)
    m.sheet(np.array([[[math.sin(math.radians(q)) * (.118 + .055 * t) * 1.05, BELT - .325 * t, math.cos(math.radians(q)) * (.098 + .036 * t)] for q in (-62, -38, -14, 10, 34, 58)] for t in (0, .35, .7, 1.0)]), TUN, .010, w=garment_w(rig, BELT - .03, .62), edge=lt(TUN, .10), ref=(0, .9, 0))
    S.add(soft.grade(m, .82, 1.02))
    S.add(T)
    # the pale facings: from either side of the neck to one line at the belt
    cw = lambda p: nw(("chest", .86), ("neck", .14))
    lw = lambda p: wmix(on(TC)(p), cw(p), float(xf.sm(1.33, 1.41, p[1])))
    for s, I, O_ in ((1, [(.084, 1.412), (.062, 1.370), (.050, 1.290), (.040, 1.200), (.040, 1.050)], [(.150, 1.404), (.126, 1.352), (.092, 1.280), (.078, 1.190), (.078, 1.050)]),
                     (-1, [(-.088, 1.410), (-.054, 1.362), (-.016, 1.278), (.014, 1.208)], [(-.150, 1.404), (-.112, 1.336), (-.054, 1.262), (-.022, 1.196)])):
        row = lambda q: [[x, y, .030 if y > 1.43 else TC.front(x, min(y, 1.40))[0][2] + (.018 if y > 1.38 else .010)] for x, y in q]
        i_, o_ = row(I), row(O_)
        g = np.array([[i, (np.array(i) + o) / 2 + [0, .002, .004], o] for i, o in zip(i_, o_)], float)
        m = Sculpt()
        m.sheet(g if s > 0 else g[:, ::-1], TRIM, .011, inner=COAT, ref=(0, 1.0, 0), w=lw, top=True, edge=lt(TRIM, .06))
        S.add(soft.grade(soft.bevel(m, .004, 60, .08), .90, 1.04))
    p, n, w = TC.ring(38, 1.300, .006)          # the small patch on the left breast
    soft.soft(S, lambda m: (m.block(p, (.036, .080, .008), SHIRT, xf.ry(38), w=w), m.block(p + n * .005 + [0, .012, 0], (.038, .006, .006), TRIM, xf.ry(38), w=w)), .002)
    soft.girdle(S, TC, BELT, .066, LEATH, BRASS, .044, 9, .013, keeper=-30, high=.050)
    # ---------------- the bag for maps, on one strap over the right shoulder
    m = Sculpt()
    strap(m, TC, [(-62, 1.408), (-40, 1.390), (-16, 1.345), (6, 1.290), (26, 1.222), (46, 1.150), (62, 1.090), (74, 1.050)], .032, .008, LEATH, .016, edge=lt(LEATH, .12))
    strap(m, TC, [(-112, 1.404), (-134, 1.360), (-154, 1.275), (-180, 1.180), (-206, 1.100), (-216, 1.060)], .032, .008, SAT, .012, edge=lt(SAT, .12))
    strap(m, KC, [(-219, 1.020), (-226, .960), (-232, .900)], .032, .008, SAT, .010, edge=lt(SAT, .12))
    S.add(soft.bevel(m, .003, 60, .15))
    bag = {"hips": .75, "coat_b_1": .25}
    R = xf.ry(8) @ xf.rz(8)
    soft.knapsack(S, (.046, .800, -.134), (.258, .240, .072), SAT, lt(SAT, .06), TRIM, bag, LEATH, pockets=False, xs=.27, M=R)
    m = Sculpt()           # the narrow pocket beside it holds the maps
    m.block((0, 0, 0), (.066, .170, .064), dk(SAT, .10), None, .0, (1.04, 1.06))
    m.block((0, .072, 0), (.076, .030, .074), dk(SAT, .02))
    S.add(soft.grade(soft.bevel(m, .006, 40, .14), .86, 1.04), R, (-.112, .806, -.122), bag)
    for x, l, q in ((-.100, .150, 6), (-.128, .180, 13)):
        t = xf.unit([-math.sin(math.radians(q)), math.cos(math.radians(q)), -.10])
        p0 = np.array([x, .822, -.112])
        soft.roll(S, p0, p0 + t * l, .0225, bag, PAP)
    # the pouch at the right hip with two maps
    hp = {"hips": .84, "coat_r_1": .16}
    c, n, _ = KC.ring(-50, .900)
    for dx, q in ((-.034, 3), (.032, -9)):
        t = xf.unit([math.sin(math.radians(-q)), math.cos(math.radians(q)), .07])
        p0 = c + np.array([dx * .72, -.02, dx * .55]) - n * .012
        soft.roll(S, p0, p0 + t * .175, .0235, hp, PAP)
    soft.belt_bag(S, KC, -50, .836, (.140, .206, .042), POU, lt(POU, .25), hp, 5, -.018)
    # ---------------- scarf: one body round the neck, one end before, one behind
    nk = lambda p: nw(("chest", .5), ("neck", .5))
    form.scarf(S, [(1.440, 1.462, .050, .050, -.064), (1.440, 1.470, .070, .060, -.092), (1.456, 1.484, .094, .084, -.120), (1.452, 1.484, .116, .102, -.138), (1.436, 1.468, .134, .114, -.150), (1.424, 1.448, .128, .106, -.142), (1.410, 1.428, .152, .124, -.152), (1.384, 1.388, .146, .126, -.146), (1.368, 1.358, .108, .108, -.116), (1.386, 1.376, .070, .070, -.080)], RUST, nk, tilt=(0, 0, .004, .006, -.012, -.022, -.012, .004, 0, 0))
    z = lambda x, y: TC.front(x, y)[0][2]
    form.end(S, [(-.052, 1.392, .116), (-.057, 1.330, .132), (-.062, 1.262, .139), (-.067, 1.205, .139)], (.074, .084, .094, .098), RUST, on(TC), (0, 0, 1), seed=.6)
    J, nm = wander.chain_of(a)
    aw = wander.along(J, nm)
    form.end(S, [(-.076, 1.400, -.136), (-.092, 1.335, -.142), (-.104, 1.262, -.134), (-.112, 1.190, -.128)], (.082, .096, .110, .118), RUST, aw, (0, 0, -1), seed=2.0)
    # ---------------- legs
    soft.trousers(S, rig, [(.800, .086, .098), (.620, .080, .092), (.520, .075, .088, 0, .5), (.455, .078, .094, .004), (.425, .084, .106, .005, .5, .001), (.380, .090, .118, .006, 0, .002), (.346, .078, .100, .006), (.315, .058, .066)], TRO, (.70, .98, .110, .092, .092), KC, 10, planes=.075)
    soft.boots(S, rig, .294, .056, BOO, .078, .116, .042, sole=sh("#574A44"), lace=sh("#C4A486"), lace_w=.0085, lace_a=23, cuffcol=TRIM, cuff_h=.060, cuff_r=.068, cuff_d=1.20, cuff_th=.014, splay=.024, shaft_d=1.16)
    for k in "lr":
        def arm(m):
            q = Sculpt()
            # a straight upper arm that swells above the elbow, a crease, a second swell below it: rings turned by half a side cut the folds into triangles
            soft.loft(q, [(-.034, .026, .040), (-.010, .044, .066), (.060, .048, .071), (.140, .049, .069), (.200, .053, .069, .002, .5, .006), (.238, .058, .071, .000, 0, .010), (.256, .050, .063, .004, .5, .006), (.292, .063, .071, .005, 0, .008), (.345, .066, .071, .003, .5, .003), (.392, .060, .066), (.424, .046, .050)], 10, COAT, soft.arm_t(rig), -1, 0, 2.3, True, True)
            form.planes(q, .055, 2, .9, 1.3, .060, .5)
            for f_ in range(len(q.f)):          # the shade the shoulder cap throws
                ix, cs, es, sg = q.f[f_]
                q.f[f_] = (ix, [np.asarray(c) * (1 - .20 * float(xf.sm(-.105, -.050, q.v[i][1]))) for i, c in zip(ix, cs)], es, sg)
            m.add(soft.grade(q, .92, 1.04))
            soft.cuff(m, soft.arm_t(rig), .384, .492, .072, .080, TRIM, .014, n=10)
            soft.mitt(m, rig, 1.34, GLO, long=.060, thumb=.010)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.head(S, rig, heads.ELI, sh("#EDBB98"), sh("#CF7F62"), sh("#453833"), sh("#7A5438"), .238, neck=.046)
    hair.eli3(S, hd, o, H, (kb, kc), sh("#51433D"))
    st = dict(hold="one", glider=1, tempo=1.06, stance={"h.y": -.006, "aB.abd": 8, "head.pitch": 0}, idle={"h.x": -.055, "h.roll": -4, "aR.ik": 0, "aL.elbow": 22, "aL.swing": 2, "fL.x": .03, "fL.z": .09, "head.yaw": 3},
              gait=dict(walk=dict(roll=3.5, arm=(0, 28), bob=.026), run=dict(arm=(2, 44), lean=10, bob=-.070), sprint=dict(lean=18, arm=(4, 60))),
              free=dict(walk=dict(arm=(0, 30), cyaw=12), run=dict(arm=(-6, 50), elbow=(84, 20), cyaw=19), sprint=dict(arm=(-4, 66), elbow=(92, 24), cyaw=21)))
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
