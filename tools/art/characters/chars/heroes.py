"""The four who play, third generation: the figures of docs/concept/expedition-cast.jpg in few, large, calm planes with softened edges, wearing what
docs/04e asks for behind them (pack, bedroll, lantern, a scarf that streams, a coat in tails)."""
import math
import numpy as np
from . import xf, faces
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
    BUCK, STEEL = sh("#9C8B78"), sh("#A9A6A4")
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
    d = dims(.075, .296, .330, .099, .800, .945, 1.165, 1.235, .126, 1.082, .200, .183, 21, (-.066, .086, .178, .012), (.0, .900, -.236), sc, BELT, .60, .190, .120, coat_open=1, twist=1, hand_s=1.10, headz=.024,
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
    strap(m, KC, [(-2, .872), (-9, .850), (-16, .826)], .028, .007, LEATH, .012, edge=lt(LEATH, .10))
    S.add(soft.bevel(m, .003, 60))
    soft.belt_bag(S, KC, -31, .762, (.112, .148, .046), POU, lt(POU, .25), {"hips": .84, "coat_r_1": .16}, 4, -.036)
    # ---------------- the pack on its two straps, the roll below it
    for s in (1, -1):
        m = Sculpt()
        strap(m, TC, [(s * q, y) for q, y in ((40, .935), (39, .985), (41, 1.045), (48, 1.086), (64, 1.106), (88, 1.112))], .036, .009, LEATH, .004, edge=lt(LEATH, .10))
        strap(m, TC, [(s * q, y) for q, y in ((92, 1.112), (114, 1.104), (132, 1.070), (143, 1.015))], .036, .009, LEATH, .004, edge=lt(LEATH, .10))
        m = soft.bevel(m, .003, 60, .15)
        soft.buckle(m, TC, s * 41, 1.040, .038, 1.0, BUCK, .015)
        S.add(m)
    soft.knapsack(S, (0, .958, -.142), (.226, .174, .104), PACK, LID, TRIM, bw, LEATH, pockets=False, xs=.25, flap=.16, taper=.46)
    soft.catch(S, (0, .900, -.236), -.190, STEEL, {"chest": 1.0}, pad=LEATH)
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
    hd, o, H = faces.head(S, rig, faces.KIRA, .240, sh("#F2BF9B"), sh("#CC8F70"), sh("#E48C70"), sh("#482C26"), sh("#4B3D37"), neckcol=sh("#AD7F65"))
    hair.kira4(S, hd, o, H, (kb, kc), sh("#96452F"), WOOL, (0, 1.446, -.110), .057, faces.Skin(faces.KIRA))
    # quick, short, bouncy: more steps for the same way, high knees, arms close and fast
    st = dict(hold="one", glider=1, shrug=20, tempo=1.0, stance={"h.y": -.014}, gaze=2,          # shrug: short arms reach up to the glider with the whole shoulder
              gait=dict(pace=.84, walk=dict(bob=.046, lift=(.16, .20, .04), arm=(2, 30), roll=4.5, hyaw=13), run=dict(arm=(0, 46), elbow=(74, 20), bob=-.092, lift=(.42, .42, .08)), sprint=dict(bob=-.080)),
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
    d = dims(.082, .360, .412, .110, .925, 1.090, 1.385, 1.496, .150, 1.332, .260, .240, 15.5, (-.076, .098, .204, .012), (0, 1.165, -.138), sc, BELT, .40, .250, .130, coat_open=1, twist=1, hand_s=1.18, headz=.021,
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
    soft.catch(S, (0, 1.165, -.138), -.100, sh("#A9A6A4"), {"chest": 1.0}, pad=LEATH)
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
    hd, o, H = faces.head(S, rig, faces.ELI, .238, sh("#EBB08D"), sh("#C27E5E"), sh("#DE8868"), sh("#2C2324"), sh("#4C382C"), neckcol=sh("#A0765C"))
    hair.eli4(S, hd, o, H, (kb, kc), sh("#483C3C"), faces.Skin(faces.ELI))
    st = dict(hold="one", glider=1, tempo=1.06, stance={"h.y": -.006, "aB.abd": 8, "head.pitch": 0}, idle={"h.x": -.055, "h.roll": -4, "aR.ik": 0, "aL.elbow": 22, "aL.swing": 2, "fL.x": .03, "fL.z": .09, "head.yaw": 3},
              gait=dict(walk=dict(roll=3.5, arm=(0, 28), bob=.026), run=dict(arm=(2, 44), bob=-.070), sprint=dict(arm=(4, 60))),
              free=dict(walk=dict(arm=(0, 30), cyaw=12), run=dict(arm=(-6, 50), elbow=(84, 20), cyaw=19), sprint=dict(arm=(-4, 66), elbow=(92, 24), cyaw=21)))
    return rig, S, st


# ================================================================== BODEN, mechanic
OCHRE3, NAVY3, NAVY3_D, TAUPE3, STEEL3 = lin("#86683D"), lin("#40454F"), lin("#383C46"), lin("#85786A"), lin("#8F8C88")


def courier():
    """2.02 m, broad and heavy: sloping shoulders under a wide hood, thick forearms. Heights and widths are read off turnaround-expedition.jpg at 6.03 mm a pixel."""
    COAT, HOOD, LIGHT, NAVY, SLEEVE, TRO = sh("#C48F55"), sh("#BE8A50"), sh("#D2A169"), sh("#55555C"), sh("#504E52"), sh("#4F4F58")
    LEATH, POU, PACK, ROLLC, GLO, BOO, CUFF, STEEL = sh("#524441"), sh("#6C554A"), sh("#6E5E4F"), sh("#B5A08C"), sh("#54433F"), sh("#5F4C42"), sh("#B9997C"), sh("#B4ABA3")
    BELT = 1.187
    sk = form.Skirt(BELT, lambda a: float(np.interp(abs(a), [0, 60, 100, 140, 180], [.757, .782, .795, .775, .758])),
                    [(1.21, .212), (1.138, .222), (1.095, .262), (1.0, .286), (.90, .304), (.76, .326)], [(1.21, .234), (1.138, .244), (1.095, .278), (1.0, .292), (.90, .302), (.76, .312)],
                    [(1.21, -.142), (1.138, -.150), (1.095, -.172), (1.0, -.176), (.90, -.180), (.76, -.190)], lambda y: (-.5 - 2.0 * min(1, max(0, (1.0 - y) / .24)), .5 + 2.6 * min(1, max(0, (1.0 - y) / .24))), pw=2.8)
    # no scarf on the sheet: both chains stay, without cloth
    sc = [(.150, 1.600, -.170), (.226, 1.500, -.300), (.262, 1.200, -.392), (.290, .880, -.352), (.262, .560, -.412)]
    sb = [(.062, 1.610, -.222), (.104, 1.520, -.358), (.112, 1.300, -.442), (.144, 1.080, -.440), (.124, .870, -.486)]
    a, b, tr = idle_chains(sc, sb, np.array([-.250, 1.180, -.330]))
    pk = [((-.110, 1.300, -.255), (.090, 1.300, -.255), .100), ((-.110, 1.200, -.255), (.090, 1.200, -.255), .100), ((-.150, 1.457, -.270), (.130, 1.457, -.270), .085)]
    d = dims(.092, .393, .425, .185, .985, 1.190, 1.620, 1.764, .272, 1.505, .285, .275, 20.5, (-.135, .160, .278, .014), (0, 1.440, -.368), sc, BELT, .76, .320, .20, coat_open=1, twist=1, headz=.033,
             calm=.30, scarf_sim=dict(k=26.0, k2=60.0, damp=5.0, grav=9.8, drag=.8, flut=.15), grip=.085, hand_s=1.62, pack=pk, trails=sk.trails() + tr, thigh_r=.140, shin_r=.115)
    rig = Human(d)
    S = Sculpt()
    S.people = S.soft = True
    bw = {"chest": .80, "spine": .20}
    gw = soft.coat_w(rig, garment_w(rig, BELT - .03, .76, split=True), BELT)
    # ---------------- coat
    T = Sculpt()
    tube(T, [(1.095, -.224, .224, -.150, .244), (1.145, -.226, .226, -.154, .248), (1.236, -.230, .230, -.158, .252), (1.268, -.260, .260, -.184, .276), (1.335, -.264, .264, -.200, .274), (1.450, -.262, .262, -.205, .250), (1.540, -.245, .245, -.196, .216, 0, .12), (1.600, -.200, .200, -.176, .172, 0, .40), (1.630, -.140, .140, -.140, .126, 0, .60)], COAT, gw, 16, True, True)
    soft.yoke(T, rig, COAT, [(.070, 1.640, 1.500, .110, .140), (.160, 1.632, 1.400, .136, .160), (.250, 1.612, 1.330, .136, .158), (.330, 1.574, 1.400, .112, .140)], n=12, th=.012)
    soft.grade(form.planes(T, .055, 4, .3, .5, 0, .4), .90, 1.05)
    TC = Cast(T)
    K = sk.cloth(gw, COAT, LIGHT, dk(COAT, .50), facing=(.100, None), band=.03, th=.014, folds=.006, hem_trim=False)
    S.add(K)
    KC = Cast(K)
    m = Sculpt()          # what shows when the coat flies open
    m.sheet(np.array([[[math.sin(math.radians(q)) * .20, y, .010 + math.cos(math.radians(q)) * .205] for q in range(-64, 65, 32)] for y in (1.18, 1.0, .82)]), TRO, .010, ref=(0, 1.0, 0), w=garment_w(rig, BELT, .76))
    S.add(soft.grade(m, .80, 1.0))
    S.add(T)
    m = Sculpt()          # the flap over the closing, one button
    strap(m, TC, line((2, 1.470), (2, 1.235), 6), .052, .006, LIGHT, .002, edge=lt(LIGHT, .06))
    S.add(soft.grade(soft.bevel(m, .003, 60, .12), .92, 1.05))
    p, n, w = TC.ring(3, 1.412, .012)
    soft.soft(S, lambda m: m.block(p, (.022, .022, .009), dk(COAT, .25), xf.ry(3), w=w), .003)
    soft.girdle(S, TC, BELT, .092, LEATH, STEEL, .100, 7, .018, keeper=-21, high=.106)
    hp = {"hips": .84, "coat_r_1": .16}
    m = Sculpt()
    strap(m, KC, [(-21, 1.140), (-23, 1.115), (-26, 1.080)], .036, .008, LEATH, .014, edge=lt(LEATH, .10))
    S.add(soft.bevel(m, .003, 60))
    soft.belt_bag(S, KC, -34, .985, (.200, .196, .066), POU, STEEL, hp, 3, -.036)
    c, n, _ = KC.ring(-39, 1.05)          # the spanner stands in the bag, its ring up
    form.wrench(S, (-.206, 1.020, c[2] + .006), (-.214, 1.252, TC.front(-.20, 1.25)[0][2] + .030), .047, STEEL, hp, (-.35, 0, 1), .020, True)
    for phi in (118, -118):
        soft.belt_bag(S, KC, phi, 1.125, (.090, .125, .060), LEATH, STEEL, {"hips": .9, "spine": .1}, 0, .004)
    # ---------------- straps, the pack with the roll on top, a spanner under it
    for s in (1, -1):
        m = Sculpt()
        strap(m, TC, [(s * q, y) for q, y in ((40, 1.235), (39, 1.320), (38, 1.420), (40, 1.525), (50, 1.600), (68, 1.628), (88, 1.634))], .062, .012, LEATH, .005, edge=lt(LEATH, .10))
        strap(m, TC, [(s * q, y) for q, y in ((92, 1.634), (114, 1.618), (134, 1.570), (146, 1.470))], .062, .012, LEATH, .010, edge=lt(LEATH, .10))
        m = soft.bevel(m, .004, 60, .15)
        soft.buckle(m, TC, s * 38.5, 1.490, .076, .92, STEEL, .018)
        S.add(m)
    soft.knapsack(S, (-.010, 1.240, -.258), (.420, .238, .138), PACK, lt(PACK, .05), sh("#CFC4B8"), bw, LEATH, pockets=False, xs=.24, flap=-.08)
    soft.bedroll(S, (-.010, 1.440, -.278), .081, .206, ROLLC, LEATH, bw, xs=(-.49, .49), n=10)
    soft.catch(S, (0, 1.440, -.368), -.340, STEEL, {"chest": 1.0}, pad=LEATH)
    form.wrench(S, (-.036, 1.170, -.250), (-.046, .985, -.228), .049, STEEL, bw, (0, 0, -1), .022)
    # ---------------- the dark collar, and the hood that lies open over both shoulders
    nk = lambda p: nw(("chest", .4), ("neck", .6))
    form.scarf(S, [(1.655, 1.735, .080, .110, -.060), (1.700, 1.765, .110, .138, -.086), (1.676, 1.752, .146, .186, -.110), (1.616, 1.700, .150, .226, -.112), (1.545, 1.620, .124, .212, -.096), (1.440, 1.540, .088, .196, -.080)], NAVY, nk, n=18, tilt=(0, 0, .006, -.008, 0), lump=.005, vee=(0, .2, .35, .5, .6, .6))
    cw = lambda p: nw(("chest", .90), ("neck", .10))
    form.cowl(S, [[(0, 1.455, .206), (0, 1.500, .244), (0, 1.478, .260), (0, 1.468, .258), (0, 1.455, .236)],
                  [(.076, 1.545, .140), (.082, 1.596, .172), (.124, 1.550, .212), (.133, 1.534, .206), (.122, 1.512, .176)],
                  [(.130, 1.620, .070), (.156, 1.684, .092), (.226, 1.642, .124), (.245, 1.622, .112), (.226, 1.594, .088)],
                  [(.120, 1.650, .000), (.156, 1.724, .000), (.236, 1.714, -.014), (.270, 1.674, -.028), (.246, 1.624, -.024)],
                  [(.104, 1.660, -.070), (.128, 1.730, -.086), (.208, 1.746, -.118), (.250, 1.668, -.146), (.218, 1.606, -.132)],
                  [(.062, 1.650, -.100), (.076, 1.716, -.126), (.108, 1.776, -.194), (.146, 1.664, -.252), (.116, 1.582, -.214)],
                  [(0, 1.645, -.110), (0, 1.712, -.138), (0, 1.780, -.210), (0, 1.660, -.274), (0, 1.566, -.222)]], HOOD, LIGHT, cw, seed=1.1)
    # ---------------- legs: two heavy folds over a turned-up cuff
    soft.trousers(S, rig, [(.880, .148, .180, .034, 0, -.032), (.740, .148, .184, .034, .5, -.030), (.632, .153, .188, .034, 0, -.009), (.562, .132, .172, .020, .5, -.018), (.468, .165, .196, .012, 0, .004), (.400, .134, .160, .006, .5, -.006), (.365, .112, .136, .002, 0, -.012), (.320, .085, .100)], TRO, (.740, 1.12, .200, .180, .140), KC, 10, planes=.085)
    soft.boots(S, rig, .292, .085, BOO, .117, .158, .046, rows=2, sole=sh("#4A403C"), lace=sh("#C0A08A"), lace_w=.0095, lace_a=26, cuffcol=CUFF, cuff_h=.112, cuff_r=.119, cuff_d=1.19, cuff_th=.018, splay=.016, shaft_d=1.24)
    for k in "lr":
        def arm(m):
            aw = soft.arm_t(rig)
            q = Sculpt()
            soft.loft(q, [(-.100, .050, .070, -.006, 0, -.030), (-.066, .112, .122, .000, .5, -.030), (.025, .145, .148, 0, 0, -.034), (.130, .149, .148, 0, .5, -.036), (.215, .141, .141, 0, 0, -.034), (.275, .138, .140, .002, .5, -.030), (.330, .112, .122, 0, 0, -.026)], 12, COAT, aw, -1, 0, 2.3, True, True)
            form.planes(q, .055, 2, .4, 1.3, .080, .5)
            m.add(soft.grade(q, .90, 1.05))
            form.patch(m, q, (.30, -.150, -.034), (-1, 0, 0), (0, 1, 0), .043, .068, POU if k == "r" else lt(COAT, .10))      # a tool pocket on the right sleeve, a plain one on the left
            q = Sculpt()
            soft.loft(q, [(.340, .086, .096, 0, 0, -.018), (.440, .090, .098, 0, .5, -.014), (.515, .082, .088, 0, 0, -.008)], 10, SLEEVE, aw, -1, 0, 2.3, True, True)
            m.add(soft.grade(form.planes(q, .05, 2, .4, 1.3, .08), .90, 1.02))
            soft.cuff(m, aw, .318, .436, .122, .128, LIGHT, .020, n=12, at=(0, -.026), depth=1.06, bev=.008)
            soft.cuff(m, aw, .500, .562, .084, .084, SLEEVE, .014, n=10, at=(0, -.006))
            soft.mitt(m, rig, 1.74, GLO, wrist=.058, flare=.066, long=.040, thumb=.012, lean=.26)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.head(S, rig, heads.BODEN, sh("#EFB68F"), sh("#D0745A"), sh("#3F302C"), sh("#4E3B32"), .255, neck=.075)
    hair.boden4(S, hd, o, H, sh("#624E46"))
    st = dict(hold="one", glider=1, tempo=1.12, heavy=1.0, leg_r=.08, stance={"fB.x": .02, "aB.abd": 21, "h.y": -.014, "aB.twist": 4}, idle={"aL.abd": 23, "aR.abd": 21, "h.x": -.045, "fL.x": .05, "fL.z": .06},
              gait=dict(walk=dict(sway=.055, roll=5, abd=23, arm=(3, 22), track=.25, bob=.030, hcross=2), run=dict(abd=26, roll=6, sway=.04, track=.35, arm=(6, 34), hcross=6, elbow=(66, 20)),
                        sprint=dict(abd=26, roll=6, sway=.03, track=.4, arm=(8, 48), hcross=8, elbow=(74, 22))),
              free=dict(walk=dict(arm=(2, 26), elbow=(24, 12), abd=24, cyaw=13), run=dict(arm=(-4, 40), elbow=(74, 20), abd=28, cyaw=20), sprint=dict(arm=(-4, 54), elbow=(82, 22), abd=27, cyaw=22)),
              aim={"gun.x": -.30, "gun.z": .90, "gun.y": .20})
    return rig, S, st


# ================================================================== SILVA, ranger
def ranger():
    """1.88 m, tall and slim in a long pale coat. Heights and widths are read off turnaround-expedition.jpg at 5.7 mm a pixel."""
    COAT, CAPE, PLUM, DRESS, TRO, LINE = sh("#E0CAB3"), sh("#DDC7B0"), sh("#6F4549"), sh("#977869"), sh("#8A6E61"), sh("#6D5A4C")
    LEATH, POU, SAT, GLO, BOO, HAIR = sh("#5E4A41"), sh("#7A6050"), sh("#957A5C"), sh("#5F4D46"), sh("#735A4B"), sh("#CDC4C0")
    BELT = 1.205
    sk = form.Skirt(BELT, lambda a: float(np.interp(a, [-180, -135, -90, -45, -4, 21, 55, 90, 135, 180], [.348, .374, .416, .474, .545, .497, .452, .416, .374, .348])),
                    [(1.23, .108), (1.165, .114), (1.12, .142), (.94, .190), (.70, .236), (.42, .285), (.34, .296)], [(1.23, .098), (1.165, .104), (1.12, .134), (.94, .178), (.70, .202), (.55, .216), (.40, .232)],
                    [(1.23, -.068), (1.165, -.074), (1.12, -.092), (.94, -.112), (.70, -.146), (.50, -.180), (.345, -.210)],
                    lambda y: (float(np.interp(y, [.545, .94, 1.17], [-3.0, 5.2, 3.0])), float(np.interp(y, [.497, .94, 1.17], [21.0, 6.0, 3.6]))), pw=2.6)
    # the first chain has no cloth on the sheet; the second carries the one long end of the scarf, before her left side
    sc = [(.092, 1.500, -.085), (.170, 1.390, -.190), (.200, 1.110, -.262), (.210, .820, -.285), (.216, .530, -.300)]
    sb = [(.078, 1.400, .158), (.084, 1.290, .164), (.092, 1.180, .160), (.100, 1.075, .166)]
    sb.append((.108, .970, .176))
    kb = dict(name="hair_b", parent="head", cloth="hair", joints=[(0, 1.600, -.112), (0, 1.440, -.142), (0, 1.270, -.150)], tip=(0, 1.120, -.150), k=46.0, k2=22.0, damp=5.0, drag=.9, quad=.12, r=.045)
    kc = dict(name="hair_c", parent="head", cloth="hair", joints=[(.112, 1.720, .062), (.120, 1.680, .060), (.121, 1.640, .056)], tip=(.110, 1.596, .052), k=60.0, hits=())
    a, b, tr = idle_chains(sc, sb, np.array([-.150, 1.150, -.200]), (kb, kc))
    b.update(k=60.0, k2=26.0, damp=4.0, drag=.9, quad=.12, flut=.6, limit=70)
    pk = [((-.175, .955, -.118), (-.075, .955, -.118), .055)]
    d = dims(.085, .430, .460, .105, 1.060, 1.235, 1.495, 1.625, .150, 1.435, .265, .245, 19, (-.080, .110, .212, .013), (0, 1.250, -.130), sc, BELT, .345, .290, .130, coat_open=1, twist=1, hand_s=1.24, headz=.038,
             calm=.40, scarf_sim=dict(k=9.0, k2=6.0, damp=2.6, grav=9.8, drag=.9, quad=.26, flut=1.0),
             hair_1=(-.098, 1.635, -.030), hair_2=(-.118, 1.560, .055), hair_3=(-.120, 1.445, .172), hair_4=(-.108, 1.325, .158), hair_tip=(-.100, 1.215, .146),
             hair_sim=dict(k=260.0, k2=120.0, damp=26.0, grav=3.0, drag=.4, quad=.10, flut=.3, r=.13, lean="chest"),
             pack=pk, trails=sk.trails() + tr, thigh_r=.095, shin_r=.085)
    rig = Human(d)
    S = Sculpt()
    S.people = S.soft = True
    gw = soft.coat_w(rig, garment_w(rig, BELT - .03, .345, split=True), BELT)
    # ---------------- coat
    T = Sculpt()
    tube(T, [(1.120, -.112, .112, -.072, .102), (1.170, -.113, .113, -.074, .104), (1.240, -.115, .115, -.076, .108), (1.268, -.131, .131, -.086, .121), (1.340, -.140, .140, -.090, .122), (1.410, -.132, .132, -.084, .106), (1.460, -.100, .100, -.072, .082, 0, .20), (1.485, -.062, .062, -.056, .058, 0, .30)], COAT, gw, 14, True, True)
    soft.yoke(T, rig, COAT, [(.040, 1.490, 1.380, .064, .070), (.090, 1.480, 1.330, .082, .080), (.140, 1.462, 1.300, .076, .076), (.178, 1.432, 1.320, .064, .068)], n=10, th=.008)
    soft.grade(form.planes(T, .045, 4, .6, .5, 0, .4), .92, 1.05)
    TC = Cast(T)
    K = sk.cloth(gw, COAT, COAT, LINE, vent=.60, facing=None, band=.03, folds=.005, hem_trim=False)
    S.add(K)
    KC = Cast(K)
    m = Sculpt()          # the brown dress under it, cut slanting
    q_ = (-64, -42, -20, 0, 20, 42, 64)
    m.sheet(np.array([[[math.sin(math.radians(q)) * (.108 + .078 * t), 1.19 - (.585 - .030 * i / 6) * t, .004 + math.cos(math.radians(q)) * (.092 + .082 * t)] for i, q in enumerate(q_)] for t in (0, .35, .7, 1.0)]), DRESS, .010, w=sk.weights(gw), edge=lt(DRESS, .06), ref=(0, .9, 0))
    S.add(soft.grade(m, .84, 1.02))
    S.add(T)
    soft.girdle(S, TC, BELT, .060, LEATH, sh("#8E7A66"), .044, 4, .012, keeper=-14, high=.052)
    hp = {"hips": .84, "coat_r_1": .16}
    m = Sculpt()
    strap(m, KC, [(-3, 1.165), (-12, 1.140), (-22, 1.112)], .026, .007, LEATH, .010, edge=lt(LEATH, .10))
    strap(m, KC, [(-46, 1.165), (-50, 1.140), (-54, 1.105)], .026, .007, LEATH, .010, edge=lt(LEATH, .10))
    strap(m, KC, [(-49, .905), (-48, .800), (-46, .700)], .034, .007, LEATH, .008, edge=lt(LEATH, .10))
    strap(m, KC, [(112, 1.120), (138, 1.085), (160, 1.045), (178, 1.005)], .050, .008, LEATH, .006, edge=lt(LEATH, .10))
    S.add(soft.bevel(m, .003, 60))
    soft.belt_bag(S, KC, -40, 1.015, (.150, .190, .052), POU, lt(POU, .25), hp, 7, -.010)
    soft.knapsack(S, (-.122, .962, -.118), (.196, .246, .094), SAT, lt(SAT, .05), sh("#D3BEA2"), {"hips": .75, "coat_b_1": .25}, LEATH, pockets=False, xs=.20, flap=.10, M=xf.ry(8))
    # ---------------- the short cape and the shawl over it
    cv = lambda p: wmix(nw(("chest", .92), ("neck", .08)), {"upper_arm_l" if p[0] > 0 else "upper_arm_r": 1.0}, .42 * float(xf.sm(.10, .24, abs(p[0]))))
    A = np.radians(np.arange(0, 360, 15))
    e_ = lambda v: np.sign(v) * np.abs(v) ** .86
    g = []
    for x, zf, zb, ys, yf in ((.100, .092, -.078, 1.478, 1.462), (.182, .128, -.100, 1.448, 1.400), (.226, .146, -.116, 1.402, 1.342), (.256, .152, -.122, 1.352, 1.290)):
        g.append([[e_(math.sin(t)) * x, ys + (yf - ys) * math.cos(t) ** 2, e_(math.cos(t)) * (zf if math.cos(t) > 0 else -zb)] for t in A])
    m = Sculpt()
    m.sheet(np.array(g), CAPE, .012, inner=dk(CAPE, .30), closed=True, ref=(0, 1.3, 0), w=cv, top=True, edge=lt(CAPE, .04))
    S.add(soft.grade(form.planes(m, .06, 3, .9, .8, .05), .88, 1.04))
    nk = lambda p: wmix(wmix(nw(("chest", .92), ("neck", .08)), {"upper_arm_l" if p[0] > 0 else "upper_arm_r": 1.0}, .30 * float(xf.sm(.12, .23, abs(p[0])))), nw(("chest", .45), ("neck", .55)), float(xf.sm(1.46, 1.54, p[1])))
    form.scarf(S, [(1.505, 1.520, .046, .050, -.054), (1.548, 1.560, .056, .062, -.062), (1.566, 1.574, .082, .086, -.076), (1.548, 1.560, .116, .118, -.086), (1.506, 1.530, .138, .142, -.092), (1.476, 1.500, .146, .142, -.092), (1.464, 1.484, .184, .164, -.100), (1.424, 1.446, .212, .180, -.110),
                   (1.376, 1.372, .226, .178, -.118), (1.362, 1.350, .222, .170, -.114), (1.385, 1.375, .180, .140, -.098)], PLUM, nk, n=20, tilt=(0, .004, .006, -.006, .010, .012, -.010, -.020, -.030, -.030, -.02), lifts=(0, 0, 0, 0, 0, 0, 0, .006, .012, .016, .01), lump=.006, seed=1.9)
    J, nm = wander.chain_of(b)
    bw_ = wander.along(J, nm)
    form.end(S, [(.074, 1.420, .150), (.080, 1.320, .164), (.088, 1.200, .162), (.098, 1.090, .168), (.106, 1.000, .176)], (.108, .114, .116, .118, .112), PLUM, bw_, (0, 0, 1), th=.016, fold=.006, slit=.045, seed=.6)
    # ---------------- legs
    soft.trousers(S, rig, [(.900, .092, .100), (.700, .090, .108, .010), (.560, .092, .120, .016, .5), (.470, .095, .128, .020), (.410, .096, .130, .022, .5), (.372, .088, .118, .018), (.345, .066, .084, .008), (.310, .052, .060)], TRO, (.78, 1.12, .112, .096, .078), KC, 10, planes=.075)
    soft.boots(S, rig, .303, .0530, BOO, .073, .128, .046, rows=3, sole=sh("#5A4A42"), lace=sh("#C4A48A"), lace_w=.0085, lace_a=24, cuffcol=sh("#7F6558"), cuff_h=.062, cuff_r=.060, cuff_d=1.24, cuff_th=.012, splay=.018, shaft_d=1.20)
    for k in "lr":
        def arm(m):
            aw = soft.arm_t(rig)
            q = Sculpt()
            soft.loft(q, [(-.034, .028, .040), (-.010, .046, .056), (.060, .050, .060), (.140, .048, .060, 0, .5), (.205, .051, .061, .001, 0, .002), (.245, .049, .059, .002, .5, .004), (.300, .060, .068, .002, 0, .006), (.345, .067, .075, .001, .5, .006), (.380, .060, .068, 0, 0, .004)], 10, COAT, aw, -1, 0, 2.3, True, True)
            form.planes(q, .055, 2, .9, 1.3, .060, .5)
            m.add(soft.grade(q, .92, 1.04))
            soft.cuff(m, aw, .362, .478, .064, .068, lt(COAT, .03), .012, n=10, depth=1.16)
            soft.mitt(m, rig, 1.40, GLO, wrist=.036, flare=.042, long=.050, thumb=.008, lean=.10)
        S.add(arm_part(rig, k, arm))
    hd, o, H = heads.head(S, rig, heads.SILVA, sh("#EDBA98"), sh("#CC7C60"), sh("#4B4144"), sh("#4B4E60"), .250, neck=.044)
    hair.silva4(S, hd, o, H, HAIR)
    TIE = sh("#7A5A4A")
    J, nm = wander.chain_of(kb)
    up = lambda f: (lambda p: wmix(f(p), {"head": 1.0}, float(xf.sm(1.545, 1.60, p[1]))))
    hair.braid(S, [[0, 1.640, -.118], [0, 1.570, -.122]] + [list(q) for q in J[1:]], .104, .040, HAIR, up(wander.along(J, nm)), 9, [(0, .35, -1), (0, .1, -1), (0, 0, -1), (0, 0, -1), (0, 0, -1)], TIE, .135)
    D_ = [np.array(d["hair_%d" % i]) for i in (1, 2, 3, 4)] + [np.array(d["hair_tip"])]
    ch = hair.chain(d, ["hair_1", "hair_2", "hair_3", "hair_4"], "hair_tip")

    def pw(p):
        w, t = ch(p)
        h = float(xf.sm(.40, .02, t))
        return wmix(w, {"head": 1.0}, h) if h > 0 else w
    hair.braid(S, D_, .108, .040, HAIR, pw, 8, [(-.6, .3, .5), (-.45, .35, .9), (-.15, .15, 1), (-.1, 0, 1), (-.1, 0, 1)], TIE, .055, .50)
    J, nm = wander.chain_of(kc)
    hair.loose(S, J, wander.along(J, nm), HAIR, [(0, -.004, -.2, .95, .030, 0)], .010, out=(.6, 0, .8))
    # tall, light, gliding: long steps without a bounce, the arms swing slowly from the shoulder
    st = dict(port=dict(x=-.22, y=-.38, z=.46, yaw=52, pitch=34, roll=-10, fast=dict(x=-.25, y=-.29, pitch=20, yaw=46)), glider=1, tempo=1.12, stance={"h.y": -.006, "aB.abd": 9, "fB.x": .02}, idle={"h.x": -.050, "h.roll": -4, "spine.roll": 3, "chest.pitch": -2, "aR.ik": 0, "aL.swing": 4, "head.yaw": 4, "fL.z": .07, "fL.x": .05},
              gait=dict(pace=1.10, walk=dict(arm=(0, 24), roll=3, bob=.018, clean=1, lean=3), run=dict(arm=(4, 38), lean=7, clean=5, bob=-.046), sprint=dict(lean=13, bob=-.044)), cy0=0,
              free=dict(walk=dict(arm=(0, 32), elbow=(18, 12), abd=9, cyaw=10), run=dict(arm=(-4, 50), elbow=(72, 24), abd=11, cyaw=16), sprint=dict(arm=(-2, 66), elbow=(82, 26), abd=10, cyaw=18)))
    return rig, S, st
