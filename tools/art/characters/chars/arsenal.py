"""The adventure's weapons and props: short bow, arrow, crossbow, bolt, frost staff, axe, shield, bell mace, the old chest and Orm's
lamp staff. Grip at the origin, in the axes of the hand sockets: Y runs through the closed fist and out at the thumb, Z the way the fingers
point, X out of the right palm. So a pistol grip looks along +Z, and hafts stand along +Y with the edge towards +Z."""
import math
import numpy as np
from . import xf
from .rig import Skel
from .parts import *
from .gear import BIRCH, BIRCH_D, BARKM, CORD, STEEL, STEEL_D, PALE, WOOD, WOOD_D, bar, octo
from .kit import HIDE, HIDE_D, IRON, IRON_D, CREAM, CREAM_D, STRAP
from .pose import SEAT

ICE_, ICE_D, FROST = lin("#7FC4DE"), lin("#4C8FB4"), lin("#CDE9F2")
BRONZE, BRONZE_D = lin("#8F6B3C"), lin("#64492B")
HORN, HORN_D = lin("#CDBDA2"), lin("#A48F74")
DEEP = lin("#23262F")
SPRUCE, SPRUCE_D = lin("#34524F"), lin("#263D3C")
BONE = lin("#D8CBB4")
GLOW = lin("#F3B463")

# ------------------------------------------------------------------ numbers the clips share with the models
BRACE, DRAW = .150, .310        # short bow: string to grip at rest, and how much further it comes
NOCK_Y = .042                   # height of the arrow over the middle of the grip
BOW_T = .65
XB_Y, XB_REST, XB_LATCH = .066, .285, .070      # crossbow: height of the string, and its z loose and latched
XB_T, XB_PULL = 1.8, (.50, .90)                 # seconds: the left hand hauls the string between these
XB_FORE = np.array([0, .012, .235])             # where the left hand holds the fore stock
STAFF_LOW = -.34                # the left fist on the frost staff, metres down the haft
SHIELD_C = np.array([.098, .0, -.150])          # middle of the shield's back in the axes of hand_socket_l
AXE_HEAD = np.array([.012, .375, .065])         # the middle of the edge
MACE_HEAD = np.array([.012, .40, -.012])
SWORD_GUARD, SWORD_TIP = .098, .605             # where the short sword's edge begins and ends, metres up from the fist; the game draws the sword at 0.8 of this


def bow_nock(t):
    """Where the string is t seconds into `draw`: metres behind the grip. Linear, so code can scrub it."""
    return BRACE + DRAW * np.clip(np.asarray(t, float) / BOW_T, 0, 1)


def xb_string(t):
    """z of the crossbow's string t seconds into `reload`: a heave that starts hard and slows as the arms load up, then the catch."""
    a, b = XB_PULL
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    over = .010 * np.exp(-((np.asarray(t, float) - b) / .035) ** 2)
    return XB_REST + (XB_LATCH - XB_REST) * (u * u * (3 - 2 * u) * .55 + .45 * u) - over


def turns(a):
    return np.asarray(a)[..., None, None]


def wrap(S, a, b, r, col, n=6, w=None, k=4, flat=1.0, up=(0, 0, 1)):
    """Leather or cord wound round a haft: a stack of short rings, each a little loose."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    pts, rad = [], []
    for i in range(k):
        for u, q in ((0, .90), (.5, 1.06), (1, .90)):
            if u or i == 0:
                pts.append(a + (b - a) * (i + u) / k), rad.append(r * q)
    S.pole(pts, rad, col, n, w, flat=flat, up=up)


def birch(S, pts, rad, seed, n=6, w=None):
    rg = rnd(seed)
    s0 = len(S.f)
    S.pole(pts, rad, BIRCH, n, w)
    for k in range(s0, len(S.f)):
        idx, cs, es, sg = S.f[k]
        if len(idx) == 4 and rg.uniform() < .22:
            S.f[k] = (idx, [mix(BIRCH_D, BARKM, .5)] * 4, es, sg)


# ------------------------------------------------------------------ bow and arrow
def short_bow():
    """A recurve of birch and horn. The string hangs from both limbs and from its own bone, so any draw bends it truly."""
    gx = -SEAT[0]                        # held in the left fist
    base = {1: np.array([0, .11, .000]), -1: np.array([0, -.11, .000])}
    tip = {s: np.array([0, s * .535, -BRACE]) for s in (1, -1)}
    nock = np.array([0, NOCK_Y, -BRACE])
    J = {"root": (0, 0, 0), "limb_u": base[1], "limb_l": base[-1], "string": nock}
    sk = Skel([("root", None), ("limb_u", "root"), ("limb_l", "root"), ("string", "root")], J)
    S = Sculpt()
    R = {"root": 1.0}
    # the riser: wood under leather, cut away on the right above the hand so the arrow lies in the middle
    prof = [(-.135, gx * .4, .002, .0135, .015), (-.085, gx * .8, .000, .015, .020), (-.045, gx, SEAT[2] + .002, .0135, .017), (.022, gx, SEAT[2] + .002, .0135, .017), (.034, gx * .9 - .004, -.002, .016, .022), (.046, -.021, .004, .0095, .024), (.085, -.018, .006, .0105, .021), (.135, gx * .4, .004, .0125, .015)]
    rings = [np.array([[x + a * c, y, z + b * q] for c, q in ((1, .45), (.55, 1), (-.55, 1), (-1, .45), (-1, -.45), (-.55, -1), (.55, -1), (1, -.45))]) for y, x, z, a, b in prof]
    S.shell(rings, [WOOD, WOOD, WOOD_D, WOOD_D, lt(WOOD, .1), WOOD, WOOD], R, True, True)
    wrap(S, (gx, -.047, SEAT[2] + .002), (gx, .026, SEAT[2] + .002), .0185, HIDE_D, 8, R, 5)
    S.block((-.005, .040, .002), (.020, .008, .034), HIDE, None, .002, w=R)                          # the shelf the arrow lies on
    # limbs: horn on the belly, birch on the back, bound where they join
    for s, b in ((1, "limb_u"), (-1, "limb_l")):
        def w(p, b=b, s=s):
            return nw(("root", 1 - float(xf.sm(.09, .26, s * p[1]))), (b, float(xf.sm(.09, .26, s * p[1]))))
        P_ = [(.105, .004), (.17, -.004), (.245, -.030), (.33, -.075), (.42, -.122), (.49, -.146), (.535, -.146), (.575, -.122), (.592, -.094)]
        wd = [.0165, .0175, .0175, .0160, .0135, .0105, .0085, .0070, .0045]
        th = [.0100, .0085, .0075, .0068, .0060, .0056, .0060, .0056, .0040]
        rings = []
        for i, (y, z) in enumerate(P_):
            a, c = P_[max(i - 1, 0)], P_[min(i + 1, len(P_) - 1)]
            t = xf.unit(np.array([0, c[0] - a[0], c[1] - a[1]]))
            n = np.array([0, -t[2], t[1]])                       # towards the target
            o = np.array([gx * .4 * max(0, 1 - i / 3), y, z])
            q = [o + [wd[i], 0, 0] + n * th[i] * .3, o + [wd[i] * .6, 0, 0] + n * th[i], o + [-wd[i] * .6, 0, 0] + n * th[i], o + [-wd[i], 0, 0] + n * th[i] * .3, o + [-wd[i] * .8, 0, 0] - n * th[i], o + [wd[i] * .8, 0, 0] - n * th[i]]
            rings.append(np.array(q) * [1, s, 1])
        S.shell(rings, lambda i, j: (WOOD_D if i in (0,) else (HORN if j in (3, 4, 5) else (BIRCH if i % 2 else lt(BIRCH, .08)))), w, True, True)
        for y, z, c in ((.150, -.001, EMBER), (.485, -.145, CORD)):
            S.pole([(gx * .1, s * (y - .012), z), (gx * .1, s * (y + .012), z - .003)], [.0200 if y < .3 else .0130] * 2, c, 6, w, flat=.72, up=(1, 0, 0))
        # string: from the limb's groove to the nock
        e = tip[s] + [0, 0, .001]
        S.pole([e + [0, s * .012, .010], e, nock], [.0028, .0028, .0025], CREAM, 4, [{b: 1.0}, {b: 1.0}, {"string": 1.0}])
    S.pole([nock + [0, .034, 0], nock, nock - [0, .034, 0]], [.0036, .0040, .0036], CORD, 5, {"string": 1.0})     # serving
    T, F = BOW_T, 21
    t = np.minimum(np.arange(F) / 30.0, T)
    z = bow_nock(t)
    rot = {}
    for s, b in ((1, "limb_u"), (-1, "limb_l")):
        L0 = np.linalg.norm(tip[s] - nock)
        out = []
        for zz in z:                     # the string does not stretch: turn the limb until it reaches
            nk = np.array([0, NOCK_Y, -zz])
            a, c = 0.0, 60.0
            for _ in range(40):
                m = (a + c) / 2
                p = base[s] + xf.rx(-s * m) @ (tip[s] - base[s])
                if np.linalg.norm(p - nk) > L0:
                    a = m
                else:
                    c = m
            out.append(-s * a)
        rot[b] = xf.rx(np.array(out))
    pos = np.stack([0 * z, 0 * z + NOCK_Y, -z], -1)
    return sk, S, {"draw": dict(t=t, rot=rot, pos={"string": pos}, loop=False)}, []


def shaft(S, l, r, head, fl, col, vane, vane2):
    """Arrow or bolt: nock at the origin, point at +Z."""
    S.pole([(0, 0, .000), (0, 0, .018), (0, 0, l - head * .7)], [r * 1.15, r, r], col, 5, up=(0, 1, 0))
    S.pole([(0, 0, -.002), (0, 0, .014)], [r * 1.5, r * 1.35], EMBER, 5, up=(0, 1, 0))
    for i in range(3):
        a = math.radians(90 + 120 * i)
        d = np.array([math.cos(a), math.sin(a), 0])
        n = np.array([-d[1], d[0], 0]) * .0011
        q = np.array([[d * r * .6 + [0, 0, .022], d * (r + fl[0]) + [0, 0, .016], d * (r + fl[0] * .82) + [0, 0, .016 + fl[1] * .55], d * r * .6 + [0, 0, .022 + fl[1]]]])[0]
        S.prism(q - n, n / .0011, .0022, vane if i == 0 else vane2)
    S.pole([(0, 0, l - head - .016), (0, 0, l - head + .006)], [r * 1.45, r * 1.25], CORD, 5, up=(0, 1, 0))


def arrow():
    S = Sculpt()
    shaft(S, .75, .0048, .060, (.020, .105), BIRCH, EMBER, CREAM)
    for a in (0, 90):                    # leaf-shaped point, crossed by a smaller one
        n = xf.rz(a) @ np.array([0, 1.0, 0])
        k = 1.0 if a == 0 else .55
        for s in (1, -1):
            S.clump([(0, 0, .686), (0, 0, .708), (0, 0, .75)], [.010 * k, .026 * k, 0], [.0025, .0045, 0], n * s, PALE if s > 0 else STEEL, back=False)
    return S, [("Tip", (0, 0, .75))]


def bolt():
    S = Sculpt()
    shaft(S, .40, .0068, .055, (.016, .075), WOOD, CREAM_D, STEEL)
    q = [np.array([[c * a, s_ * a, z] for c, s_ in ((1, 0), (0, 1), (-1, 0), (0, -1))]) for a, z in ((.0062, .332), (.0115, .352), (.0005, .40))]
    S.shell(q, [STEEL_D, PALE], None, True, True)
    return S, [("Tip", (0, 0, .40))]


# ------------------------------------------------------------------ crossbow
def crossbow():
    """A hunter's crossbow, heavy and plain: red-brown stock, steel bow lashed on with cord, a stirrup in front."""
    st = lambda y0, y1, w, c=.3: octo((y0 + y1) / 2, w, abs(y1 - y0) / 2, c)
    arms = {1: np.array([.045, .046, .345]), -1: np.array([-.045, .046, .345])}
    nock = np.array([0, XB_Y, XB_REST])
    J = {"root": (0, 0, 0), "arm_l": arms[1], "arm_r": arms[-1], "string": nock}
    sk = Skel([("root", None), ("arm_l", "root"), ("arm_r", "root"), ("string", "root")], J)
    S, B = Sculpt(), Sculpt()
    secs = [(-.300, -.092, .046, .020), (-.200, -.062, .050, .021), (-.110, -.020, .044, .019), (-.045, -.004, .054, .021), (.030, .008, .055, .023)]
    bar(B, -.318, -.300, st(-.094, .046, .021), st(-.094, .048, .022), STEEL_D)
    for a, b in zip(secs[:-1], secs[1:]):
        bar(B, a[0], b[0], st(*a[1:]), st(*b[1:]), WOOD)
    bar(B, .030, .300, st(.008, .055, .023), st(.010, .055, .022), WOOD)
    bar(B, .300, .392, st(.004, .055, .027), st(.012, .055, .024), WOOD_D)
    B.block((0, -.042, -.004), (.030, .098, .040), HIDE_D, xf.rx(13), .008)                     # grip
    B.block((0, -.092, -.016), (.035, .014, .047), STEEL_D, xf.rx(13), .003)
    for s in (1, -1):                    # rail the bolt runs in, side plates
        B.block((s * .0125, .0585, .175), (.010, .008, .43), PALE)
        B.block((s * .0225, .034, .045), (.004, .030, .100), STEEL)
    B.pole([(0, .058, XB_LATCH - .012), (0, .070, XB_LATCH - .016), (0, .076, XB_LATCH - .006)], [.010, .009, .005], STEEL_D, 5, up=(1, 0, 0))      # the nut
    B.pole([(0, .008, .022), (0, -.030, .030), (0, -.036, .062), (0, .008, .088)], [.0045] * 4, STEEL_D, 4)
    B.pole([(0, .006, .048), (0, -.020, .040)], [.0045, .003], STEEL_D, 4)
    B.block((0, .064, -.030), (.014, .018, .030), STEEL_D, None, .003)                          # rear sight
    for x in (.0, .022, -.022):
        B.pole([(x * .8, .004, .325 + abs(x) * .3), (x, .060, .335 + abs(x) * .3)] if x else [(0, -.002, .345), (0, .010, .345)], [.0085, .0085], CORD, 4)
    B.pole([(-.024, .030, .350), (-.034, .030, .400), (-.022, .030, .440), (.022, .030, .440), (.034, .030, .400), (.024, .030, .350)], [.0055] * 6, STEEL, 4, up=(0, 1, 0))
    wrap(B, (0, .024, .205), (0, .024, .262), .0315, HIDE, 8, None, 3)
    B.weigh(0, {"root": 1.0})
    S.add(B)
    for s, b in ((1, "arm_l"), (-1, "arm_r")):
        def w(p, b=b):
            k = float(xf.sm(.035, .13, abs(p[0])))
            return nw(("root", 1 - k), (b, k))
        P_ = [(0, .366), (.05, .366), (.12, .358), (.20, .336), (.275, .302), (.315, XB_REST + .006), (.340, XB_REST + .012)]
        hh, tt = [.019, .019, .017, .0145, .0115, .009, .006], [.0085, .0085, .0075, .0065, .0055, .0050, .004]
        rings = []
        for i, (x, z) in enumerate(P_):
            a, c = P_[max(i - 1, 0)], P_[min(i + 1, len(P_) - 1)]
            t = xf.unit(np.array([c[0] - a[0], 0, c[1] - a[1]]))
            n = np.array([-t[2], 0, t[0]])
            o = np.array([x, .046, z])
            rings.append(np.array([o + [0, hh[i] * q, 0] + n * tt[i] * k for q, k in ((1, .3), (.6, 1), (-.6, 1), (-1, .3), (-.7, -1), (.7, -1))]) * [s, 1, 1])
        S.shell(rings, lambda i, j: STEEL_D if i == 0 else ((lt(STEEL, .10) if j in (0, 1, 5) else STEEL) if i < 5 else EMBER), w, False, True)
        e = np.array([s * .318, .046, XB_REST])
        S.pole([e + [s * .006, 0, .012], e, nock], [.0032, .0032, .0030], CREAM, 4, [{b: 1.0}, {b: 1.0}, {"string": 1.0}])
    S.pole([nock + [.040, -.001, 0], nock, nock - [.040, .001, 0]], [.0040, .0044, .0040], CORD, 5, {"string": 1.0}, up=(0, 1, 0))
    F = int(round(XB_T * 30)) + 1
    t = np.arange(F) / 30.0
    z = xb_string(t)
    rot = {}
    for s, b in ((1, "arm_l"), (-1, "arm_r")):
        e = np.array([s * .318, .046, XB_REST])
        L0 = np.linalg.norm(e - nock)
        out = []
        for zz in z:
            a, c = 0.0, 60.0
            for _ in range(40):
                m = (a + c) / 2
                p = arms[s] + xf.ry(s * m) @ (e - arms[s])
                if np.linalg.norm(p - [0, XB_Y, zz]) > L0:
                    a = m
                else:
                    c = m
            out.append(s * a)
        rot[b] = xf.ry(np.array(out))
    return sk, S, {"reload": dict(t=t, rot=rot, pos={"string": np.stack([0 * z, 0 * z + XB_Y, z], -1)}, loop=False)}, [("Muzzle", None, (0, XB_Y, .455))]


# ------------------------------------------------------------------ staff, axe, shield, mace
def crystal(S, c, d, r, l, col, em=.35, n=5, seed=1, side=(0, 0, 1)):
    """A six-planed ice crystal: a waist, a long point ahead and a short one behind."""
    c, d = np.asarray(c, float), xf.unit(np.asarray(d, float))
    M = xf.frame_yz(d, np.asarray(side, float) + 1e-3)
    rg = rnd(seed)
    a = (np.arange(n) + .3) * 2 * math.pi / n
    k = rg.uniform(.88, 1.12, n)
    ring = lambda y, q: np.stack([np.cos(a) * r * q * k, np.full(n, y) + rg.uniform(-.03, .03, n) * l, np.sin(a) * r * q * k], 1) @ M.T + c
    s0, f0 = S.mark(), len(S.f)
    S.shell([ring(-l * .30, .62), ring(-l * .02, 1.0), ring(l * .34, .74)], lambda i, j: (col, lt(col, .22), ICE_D)[(i + j) % 3], None, False, False)
    a_, b_ = s0, s0 + 2 * n
    p, q = S.add_v([c + d * l * .62]), S.add_v([c - d * l * .46])
    for j in range(n):
        i = (j + 1) % n
        S.add_f([b_ + j, b_ + i, p], lt(col, .30) if j % 2 else col)
        S.add_f([a_ + i, a_ + j, q], ICE_D)
    S._outward(s0)
    for i in range(f0, len(S.f)):
        ix, cs, es, sg = S.f[i]
        m = xf.unit(np.cross(S.v[ix[1]] - S.v[ix[0]], S.v[ix[2]] - S.v[ix[0]]))
        if m @ (np.mean([S.v[k_] for k_ in ix], 0) - c) < 0:
            ix, cs = ix[::-1], cs[::-1]
        S.f[i] = (ix, cs, [em] * len(ix), sg)


def frost_staff():
    """Eli's staff: a pale root that has closed its fingers round a piece of the oldest ice."""
    S = Sculpt()
    x, z = SEAT[0], SEAT[2]
    p = [(x, -.85, z), (x + .004, -.60, z + .006), (x - .002, -.30, z - .003), (x, -.06, z), (x, .10, z), (x - .003, .34, z - .006), (x + .002, .52, z - .012), (x, .60, z - .006)]
    birch(S, p, [.0125, .0145, .0150, .0150, .0150, .0165, .0190, .0250], 4, 7)
    S.pole([(x, -.862, z), (x, -.815, z + .001)], [.0125, .0175], STEEL_D, 6)
    wrap(S, (x, -.095, z), (x, .085, z), .0175, HIDE_D, 7, None, 6)
    wrap(S, (x + .001, -.425, z + .004), (x - .001, -.265, z), .0200, HIDE_D, 6, None, 4)
    for y, c in ((.105, BRONZE), (-.115, BRONZE), (.545, BRONZE)):
        S.pole([(x, y - .010, z - .010 * (y > .3)), (x, y + .010, z - .010 * (y > .3))], [.0205 if y < .3 else .0265] * 2, c, 7)
    c = np.array([x, .735, z + .026])
    # four roots rise round the crystal, the front one short so that it looks out towards +Z
    for a, l, tw in ((180, .245, 12), (65, .215, -10), (-65, .220, 10), (0, .075, 0)):
        q = math.radians(a)
        d = np.array([math.sin(q), 0, math.cos(q)])
        e = np.array([math.cos(q), 0, -math.sin(q)]) * tw * .001
        o = np.array([x, .585, z - .004])
        S.pole([o + d * .010, o + d * .044 + [0, l * .22, 0], o + d * .066 + e + [0, l * .52, .004], o + d * .056 + e * 2 + [0, l * .82, .012], o + d * .026 + e * 2.4 + [0, l, .022]], [.0145, .0130, .0105, .0080, .0025], BIRCH if a else BIRCH_D, 5)
    crystal(S, c, (.05, 1, .16), .040, .185, ICE_, .42, 6, 3)
    crystal(S, c + [.030, -.062, .016], (.6, .8, .5), .018, .080, ICE_, .30, 5, 8)
    crystal(S, c + [-.032, -.050, .004], (-.7, .7, .2), .016, .072, ICE_D, .30, 5, 9)
    # a strip of cloth and two feathers under the head
    S.sheet(np.array([[[x + .020, .530, z - .024], [x + .024, .530, z + .010]], [[x + .034, .465, z - .030], [x + .040, .462, z + .004]], [[x + .030, .395, z - .036], [x + .036, .388, z - .004]], [[x + .042, .325, z - .030], [x + .046, .335, z - .008]]]), EMBER, .003, ref=(0, .4, 0), top=True)
    for a, l in ((-38, .115), (-62, .090)):
        d = xf.unit(np.array([math.sin(math.radians(a)), -1.5, .3]))
        b = np.array([x - .020, .535, z - .010])
        S.clump([b, b + d * l * .55, b + d * l], [.006, .020, 0], [.001, .003, 0], (-.3, 0, 1), CREAM if l > .1 else SPRUCE)
    return S, [("Muzzle", tuple(c + [0, .02, .03]))]


def blade(S, prof, th, col, edge, bev):
    """Flat steel in the YZ plane, x the thickness: prof is the outline, bev the same outline drawn in where the bevel begins."""
    x = SEAT[0]
    n = len(prof)
    s0 = S.mark()
    o = [S.add_v([[x, y, z] for y, z in prof])]
    for s in (1, -1):
        o.append(S.add_v([[x + s * th, y, z] for y, z in bev]))
    for s, b in ((1, o[1]), (-1, o[2])):
        for i in range(n):
            j = (i + 1) % n
            f = [o[0] + i, o[0] + j, b + j, b + i]
            S.add_f(f if s < 0 else f[::-1], edge(i))
        f = [b + i for i in range(n)]
        S.add_f(f if s < 0 else f[::-1], col)
    S._outward(s0)


def mark(S, a, b, wa, wb, n, col):
    """A cut, a seam or a spot of wear: a sliver from a to b that lies on whatever is under it and looks along n."""
    a, b, n = np.asarray(a, float), np.asarray(b, float), xf.unit(np.asarray(n, float))
    s = xf.unit(np.cross(b - a, n)) / 2
    q = [a + s * wa, a - s * wa, b - s * wb, b + s * wb] if wb > 0 else [a + s * wa, a - s * wa, b]
    i0 = S.add_v(q)
    f = [i0 + k for k in range(len(q))]
    S.add_f(f if np.cross(q[1] - q[0], q[2] - q[0]) @ n > 0 else f[::-1], col)


def lacing(S, a, b, r, col, turns_=3, w=.0034, n=6):
    """A cord crossed over a wrapped grip, once each way."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    for s in (1, -1):
        k = turns_ * n
        S.pole([a + (b - a) * i / k + np.array([math.sin(s * i * 2 * math.pi / n), 0, math.cos(s * i * 2 * math.pi / n)]) * r for i in range(k + 1)], [w] * (k + 1), col, 3)


def short_sword():
    """Kira's: a short broad blade out of some older winter. A deep fuller, a plain bar of iron for a guard, leather gone dark, a pommel worn round;
    frost has got into the metal under the guard and never left."""
    S = Sculpt()
    x, z = SEAT[0], SEAT[2]
    g, e = SWORD_GUARD, SWORD_TIP
    # (height, half width, half thickness, half width of the fuller, its depth 0..1): nearly parallel, a little waist, and a point that comes late
    st = [(g - .012, .0385, .0072, .0115, 0), (g + .010, .0385, .0072, .0115, .65), (g + .070, .0372, .0069, .0110, .65), (g + .150, .0358, .0066, .0104, .65), (g + .240, .0352, .0062, .0096, .65), (g + .318, .0360, .0058, .0078, .60), (g + .365, .0360, .0054, .0050, 0), (g + .428, .0305, .0047, .0030, 0),
          (e - .026, .0155, .0032, .0012, 0)]
    nick = {(3, 0): -.0024, (5, 0): -.0032, (4, 6): .0028}                  # the edge has met other edges
    rings = []
    for i, (y, w, t, f, d) in enumerate(st):
        bev = w - .0112 if i < 7 else w * .52
        q = [(0, w), (t, bev), (t, f), (t * (1 - d) + .0008, 0), (t, -f), (t, -bev), (0, -w), (-t, -bev), (-t, -f), (-t * (1 - d) - .0008, 0), (-t, f), (-t, bev)]
        rings.append(np.array([[x + a, y + (.0016 if k in (0, 6) else 0) * (i % 2), z + b + nick.get((i, k), 0)] for k, (a, b) in enumerate(q)]))
    COLD, RUSTY = mix(FROST, PALE, .35), mix(STEEL_D, lin("#7A4A33"), .45)

    def tone(i, j):
        if j in (0, 5, 6, 11):
            return FROST if i == 0 else (lt(PALE, .10) if (i + j) % 4 else PALE)       # the ground edge catches the light
        if j in (2, 3, 8, 9):
            return COLD if i == 0 else mix(mix(STEEL, STEEL_D, .45), ICE_, (.50, .30, .14, 0, 0)[i - 1]) if i < 6 else lt(STEEL, .10)
        return mix(STEEL, FROST, .55) if i == 0 else mix(lt(STEEL, .20 if (i + (j > 5)) % 2 else .09), FROST, (.22, .10)[i - 1] if i < 3 else 0)
    S.shell(rings, tone, None, True, False)
    b0 = len(S.v) - 12
    p = S.add_v([[x, e, z + .0015]])
    c0 = np.array([x, e - .02, z])
    for k in range(12):
        f = [b0 + k, b0 + (k + 1) % 12, p]
        m = np.cross(S.v[f[1]] - S.v[f[0]], S.v[f[2]] - S.v[f[0]])
        S.add_f(f if m @ (np.mean([S.v[i] for i in f], 0) - c0) > 0 else f[::-1], PALE if k in (0, 5, 6, 11) else lt(STEEL, .18))
    for s in (1, -1):                    # old cuts, a bloom of rust, and rime creeping out of the guard
        n = (s, 0, 0)
        X = x + s * .0074
        mark(S, (X, g + .160, z + .0235), (X - s * .0004, g + .196, z + .0125), .0032, 0, n, PALE)
        mark(S, (X - s * .0006, g + .275, z - .0225), (X - s * .0008, g + .236, z - .0118), .0030, 0, n, PALE)
        mark(S, (X - s * .0012, g + .345, z + .0220), (X - s * .0016, g + .395, z + .0040), .0034, 0, n, PALE)
        mark(S, (X, g + .078, z - .0205), (X - s * .0002, g + .116, z - .0180), .0075, .0035, n, RUSTY)
        for zz, l in ((.0205, .062), (.0150, .040), (-.0165, .052), (-.0220, .030)):
            mark(S, (X + s * .0002, g + .006, z + zz), (X + s * .0001, g + .006 + l, z + zz * .94), .0065, 0, n, FROST)
    # guard: one bar, thicker at the ends, hammered flat where the blade goes in
    G = [(-.074, .0085, .0095), (-.066, .0105, .0120), (-.030, .0082, .0092), (0, .0120, .0100), (.030, .0082, .0092), (.066, .0105, .0120), (.074, .0085, .0095)]
    S.shell([np.array([[x + a * u, g - .014 - .0035 * abs(zz) / .07 * 2 + b * v, z + zz] for u, v in ((1, .45), (.5, 1), (-.5, 1), (-1, .45), (-1, -.45), (-.5, -1), (.5, -1), (1, -.45))]) for zz, a, b in G],
            lambda i, j: IRON if j == 1 or i in (0, 5) and j in (0, 2) else (IRON_D if j in (0, 2, 7) else dk(IRON_D, .18)), None, True, True, capcol=IRON)
    S.pole([(x, g - .034, z), (x, g - .022, z)], [.0195, .0215], BRASS, 8, flat=.86, up=(1, 0, 0))
    # grip: leather over a swelling core, a cord laid over it, two brass collars
    H = [(-.094, .0165), (-.075, .0182), (-.050, .0172), (-.022, .0190), (.006, .0194), (.034, .0176), (.066, .0168)]
    S.shell([np.array([[x + math.sin((k + .5) * math.pi / 4) * r * .86, y, z + math.cos((k + .5) * math.pi / 4) * r] for k in range(8)]) for y, r in H], lambda i, j: HIDE_D if (i + j // 2) % 2 else dk(HIDE_D, .12), None, True, True)
    lacing(S, (x, -.088, z), (x, .060, z), .0178, lin("#8A6A4C"), 2, .0026, 6)
    S.pole([(x, -.106, z), (x, -.092, z)], [.0200, .0188], BRASS, 8, flat=.88, up=(1, 0, 0))
    # pommel: a flattened nut, its corners gone, with the end of the tang riveted over
    S.shell([np.array([[x + math.sin((k + .5) * math.pi / 4) * r * .72, y, z + math.cos((k + .5) * math.pi / 4) * r] for k in range(8)]) for y, r in ((-.104, .0150), (-.113, .0270), (-.128, .0300), (-.143, .0255), (-.152, .0130))],
            lambda i, j: (IRON_D, IRON, IRON_D, mix(IRON_D, RUSTY, .5))[i] if j % 3 else lt(IRON, .08), None, True, True, capcol=IRON_D)
    S.pole([(x, -.150, z), (x, -.1575, z)], [.0070, .0050], PALE, 6)
    for s in (1, -1):                    # a coin of old brass let into each cheek
        S.pole([(x + s * .0195, -.128, z), (x + s * .0228, -.128, z)], [.0115, .0095], BRASS, 6, up=(0, 1, 0))
    return S, [("Edge", (x, e, z)), ("Guard", (x, g, z))]


def axe():
    """Boden's axe: a bearded blade on a bent ash haft, a square poll behind."""
    S = Sculpt()
    x, z = SEAT[0], SEAT[2]
    p = [(x, -.165, z - .014), (x, -.135, z - .006), (x, -.06, z), (x, .05, z + .001), (x, .17, z + .004), (x, .30, z + .002), (x, .435, z - .002)]
    r = [.0185, .0165, .0145, .0145, .0145, .0150, .0150]
    S.pole(p, r, WOOD, 8, flat=.82, up=(1, 0, 0))
    wrap(S, (x, -.115, z - .003), (x, .065, z + .001), .0175, HIDE_D, 8, None, 7)
    for y in (.078, -.128):
        S.pole([(x, y - .007, z), (x, y + .007, z)], [.0205] * 2, EMBER, 8)
    # eye and poll
    S.block((x, .375, z), (.040, .072, .050), STEEL_D, None, .007)
    S.block((x, .377, z - .044), (.034, .052, .046), STEEL, None, .006)
    S.pole([(x, .425, z - .002), (x, .447, z - .002)], [.0155, .0115], PALE, 8, flat=.8, up=(1, 0, 0))
    zb = z + .018
    prof = [(.350, zb), (.402, zb), (.420, zb + .040), (.452, zb + .082), (.462, zb + .098), (.420, zb + .117), (.360, zb + .122), (.300, zb + .112), (.248, zb + .086), (.262, zb + .072), (.312, zb + .048), (.340, zb + .026)]
    bev = [(.352, zb), (.400, zb), (.414, zb + .040), (.440, zb + .074), (.440, zb + .080), (.410, zb + .090), (.360, zb + .094), (.308, zb + .086), (.272, zb + .072), (.272, zb + .068), (.316, zb + .050), (.344, zb + .028)]
    blade(S, prof, .0085, STEEL, lambda i: PALE if 4 <= i <= 7 else STEEL_D, bev)
    # his mark in brass on both cheeks
    for s in (1, -1):
        for a, b in (((.345, zb + .030), (.372, zb + .060)), ((.372, zb + .060), (.398, zb + .030))):
            a, b = np.array(a), np.array(b)
            d = (b - a) / np.linalg.norm(b - a)
            n = np.array([-d[1], d[0]]) * .0035
            q = [np.array([x + s * .0100, *v]) for v in (a + n, b + n, b - n, a - n)]
            i0 = S.add_v(q)
            nr = np.cross(q[1] - q[0], q[2] - q[0])
            f = [i0, i0 + 1, i0 + 2, i0 + 3]
            S.add_f(f if nr[0] * s > 0 else f[::-1], BRASS)
    S.pole([(x, -.150, z - .012), (x + .012, -.200, z - .020), (x + .004, -.245, z - .016)], [.0035, .0035, .0035], EMBER, 4)      # wrist cord
    # what one sees with it held up to the eye: iron tongues down the haft with their rivets, a cord over the leather, a bright line round the eye, and an edge that has been used
    lacing(S, (x, -.108, z - .002), (x, .058, z + .001), .0176, lin("#8A6A4C"), 2, .0026)
    for s in (1, -1):
        S.block((x + s * .0150, .292, z + .002), (.0050, .105, .0160), IRON_D, None, .0015)
        for y in (.262, .312):
            S.pole([(x + s * .0170, y, z + .002), (x + s * .0200, y, z + .002)], [.0050, .0036], PALE, 5, up=(0, 1, 0))
        for zz in (.0215, -.0215):
            mark(S, (x + s * .0205, .347, z + zz * .72), (x + s * .0205, .404, z + zz * .72), .0026, .0026, (s, 0, 0), IRON)
        X = x + s * .0090
        mark(S, (X, .310, zb + .083), (X, .336, zb + .060), .0040, 0, (s, 0, 0), PALE)
        mark(S, (X, .424, zb + .080), (X, .402, zb + .066), .0036, 0, (s, 0, 0), PALE)
        mark(S, (X, .368, zb + .092), (X, .352, zb + .074), .0030, 0, (s, 0, 0), PALE)
        mark(S, (X, .300, zb + .066), (X, .284, zb + .076), .0070, .0030, (s, 0, 0), dk(STEEL_D, .1))
        for y0, y1, zz in ((.120, .215, .006), (.150, .250, -.004)):          # the grain of the ash, opened by years
            mark(S, (x + s * .0126, y0, z + zz + .003), (x + s * .0126, y1, z + zz + .004), .0024, 0, (s, 0, 0), WOOD_D)
    S.block((x, .440, z - .002), (.006, .016, .022), IRON, None, .001)                     # the wedge in the end grain
    for q in ((.352, -.0675), (.392, -.0675)):                                                    # a poll that has driven tent pegs
        mark(S, (x - .012, q[0], z + q[1]), (x + .010, q[0] + .010, z + q[1]), .0050, .0020, (0, 0, -1), PALE)
    return S, [("Edge", tuple(AXE_HEAD + [0, -.01, .055]))]


def shield():
    """Round, 0.75 m, planked, with an iron rim and boss. Worn on the forearm: its back lies along the arm and it looks along +X."""
    S = Sculpt()
    n = 20
    R = .375
    c = SHIELD_C
    a = (np.arange(n) + .5) * 2 * math.pi / n
    # (radius, out): a shallow bowl
    dome = lambda r: .052 * (1 - (r / R) ** 2)
    ring = lambda r, o=0.0: np.stack([np.full(n, dome(r) + o), np.cos(a) * r, np.sin(a) * r], 1) + c
    cols = [SPRUCE, lt(SPRUCE, .06), dk(SPRUCE, .06), SPRUCE, lt(SPRUCE, .10)]

    def face(o, flip, pal, inner):
        """Planks run up and down: strips of the bowl, each its own tone."""
        zs = [-R + .022, -.225, -.125, -.030, .060, .155, .250, R - .022]
        for k in range(len(zs) - 1):
            z0, z1 = zs[k], zs[k + 1]
            g = []
            for u in np.linspace(-1, 1, 5):
                row = []
                for z in (z0, z1):
                    y = u * math.sqrt(max((R - .012) ** 2 - z * z, 0))
                    row.append(c + [dome(math.hypot(y, z)) + o, y, z])
                g.append(row)
            i0 = S.add_v(np.array(g).reshape(-1, 3))
            for q in range(4):
                f = [i0 + q * 2, i0 + q * 2 + 1, i0 + q * 2 + 3, i0 + q * 2 + 2]
                nr = np.cross(S.v[f[1]] - S.v[f[0]], S.v[f[2]] - S.v[f[0]])
                S.add_f(f if (nr[0] > 0) != flip else f[::-1], pal[k % len(pal)])
    back = [lin("#6E4C39"), lin("#7B5740"), lin("#654534"), lin("#745038")]
    face(.012, False, cols, False)
    face(-.002, True, back, True)
    # rim
    S.shell([ring(R - .030, .018), ring(R - .004, .020), ring(R + .003, .008), ring(R - .002, -.008), ring(R - .030, -.007)], [IRON, IRON_D, IRON_D, IRON_D], None, False, False)
    # the mark: two peaks and a sun, in cream, painted across the planks
    C = np.array([c[0], c[1], c[2]])

    def stroke_(pts, w, col, lift=.0145):
        P_ = []
        for p, q in zip(pts[:-1], pts[1:]):
            k = max(1, int(np.ceil(np.linalg.norm(np.subtract(q, p)) / .06)))
            P_ += [np.add(p, np.subtract(q, p) * i / k) for i in range(k)]
        P_ = np.array(P_ + [pts[-1]], float)
        L = []
        for i, p in enumerate(P_):
            d0, d1 = xf.unit(P_[i] - P_[i - 1]) if i else None, xf.unit(P_[i + 1] - P_[i]) if i < len(P_) - 1 else None
            d0 = d1 if d0 is None else d0
            d1 = d0 if d1 is None else d1
            m = xf.unit(d0 + d1)
            nn = np.array([-m[1], m[0]])
            k = w / 2 / max(.45, abs(nn @ np.array([-d0[1], d0[0]])))
            for s in (1, -1):
                z, y = p + nn * k * s
                L.append(C + [dome(math.hypot(y, z)) + lift, y, z])
        i0 = S.add_v(np.array(L))
        for i in range(len(P_) - 1):
            f = [i0 + 2 * i, i0 + 2 * i + 1, i0 + 2 * i + 3, i0 + 2 * i + 2]
            nr = np.cross(S.v[f[1]] - S.v[f[0]], S.v[f[2]] - S.v[f[0]])
            S.add_f(f if nr[0] > 0 else f[::-1], col)
    stroke_([(-.300, -.120), (-.165, .060), (-.120, .010), (.0, .225), (.120, .010), (.165, .060), (.300, -.120)], .032, CREAM)
    stroke_([(-.225, -.190), (.225, -.190)], .024, EMBER)
    # boss
    b = lambda r, o: np.stack([np.full(10, o), np.cos((np.arange(10) + .5) * .2 * math.pi) * r, np.sin((np.arange(10) + .5) * .2 * math.pi) * r], 1) + c
    S.shell([b(.090, .060), b(.086, .070), b(.064, .076), b(.050, .100), b(.022, .116)], [IRON_D, IRON, IRON_D, IRON], None, False, True)
    for i in range(8):                   # rivets
        t = 2 * math.pi * (i + .5) / 8
        S.block(c + [dome(R) + .019, math.cos(t) * (R - .017), math.sin(t) * (R - .017)], (.008, .013, .013), PALE)
    # behind: a batten, the strap over the forearm, the bar in the fist
    for y in (.150, -.150):              # bent to the bowl: a straight one would come out at the front
        zs = (-.28, -.15, 0, .15, .28)
        S.shell([np.array([[c[0] + dome(math.hypot(y, zz)) + u - .003, c[1] + y + v * .017 * (.8 if abs(zz) > .2 else 1), c[2] + zz] for u, v in ((0, 1), (0, -1), (-.015, -.85), (-.015, .85))]) for zz in zs], WOOD_D, None, True, True)
        for zz in (-.23, .23):
            S.pole([c + [dome(math.hypot(y, zz)) - .016, y, zz], c + [dome(math.hypot(y, zz)) - .023, y, zz]], [.0085, .0060], IRON, 5, up=(0, 1, 0))
    gx, gz = -SEAT[0], SEAT[2]
    S.pole([(c[0] + .036, .158, gz), (gx + .030, .108, gz), (gx, .060, gz), (gx, -.060, gz), (gx + .030, -.108, gz), (c[0] + .036, -.158, gz)], [.010, .011, .013, .013, .011, .010], HIDE_D, 6, up=(1, 0, 0))
    # wear: seams between the planks, cuts that went through the paint to pale wood, iron clamps over the rim, a bright edge round the boss
    on = lambda y, z, lift=.0132: c + [dome(math.hypot(y, z)) + lift, y, z]
    lie = lambda y, z: xf.unit(np.array([1.0, .104 * y / R ** 2, .104 * z / R ** 2]))
    for z in (-.225, -.125, -.030, .060, .155, .250):
        h = math.sqrt((R - .034) ** 2 - z * z)
        ys = np.linspace(-h, h, 5)
        for y0, y1 in zip(ys[:-1], ys[1:]):
            mark(S, on(y0, z), on(y1, z), .0042, .0042, lie((y0 + y1) / 2, z), dk(SPRUCE_D, .25))
    raw = lin("#B08A63")
    for y0, z0, y1, z1, w in ((.215, .115, .120, .200, .011), (.060, -.255, .150, -.205, .010), (-.080, .230, -.150, .120, .012), (-.250, -.060, -.215, .045, .009), (.250, -.090, .205, -.130, .012), (-.095, -.130, -.130, -.205, .008)):
        mark(S, on(y0, z0, .0150), on((y0 + y1) / 2, (z0 + z1) / 2, .0150), w * .5, w, lie(y0, z0), raw)
        mark(S, on((y0 + y1) / 2, (z0 + z1) / 2, .0150), on(y1, z1, .0150), w, 0, lie(y1, z1), raw)
    for t in (45, 135, 225, 315):
        d = np.array([0, math.cos(math.radians(t)), math.sin(math.radians(t))])
        q = np.array([0, -d[2], d[1]])
        S.shell([np.array([c + d * r + q * h_ * (1 if k in (0, 1) else -1) + [o + (.005 if k in (1, 2) else 0), 0, 0] for k in range(4)]) for r, o, h_ in ((R - .062, .020, .013), (R - .028, .024, .017), (R + .006, .012, .017))], lambda i, j: (STEEL, lt(STEEL, .12))[i] if j == 1 else STEEL_D, None, True, True)
        S.pole([c + d * (R - .046) + [.026, 0, 0], c + d * (R - .046) + [.031, 0, 0]], [.0065, .0045], PALE, 5, up=(0, 1, 0))
    S.shell([b(.0885, .0605), b(.0925, .0665), b(.0865, .0712)], [IRON, PALE], None, False, False)
    mark(S, c + [.0905, .040, .038], c + [.0800, .058, .018], .006, 0, (1, .4, .3), PALE)
    zc = -.235
    arc = [(c[0] + .036, .152), (.050, .118), (-.040, .104), (-.088, .050), (-.092, -.045), (-.044, -.102), (.050, -.118), (c[0] + .036, -.152)]
    S.pole([(x, y, zc) for x, y in arc], [(.024, .0045)] * 8, HIDE, 4, up=(0, 0, 1))
    return S, []


def bell_mace():
    """Edda's: a hand bell grown heavy. The mouth looks away from the fist, ribs of iron run down it, and the clapper is a river stone."""
    S = Sculpt()
    x, z = SEAT[0], SEAT[2]
    S.pole([(x, -.150, z), (x, -.05, z), (x, .10, z), (x, .275, z)], [.0150, .0145, .0145, .0170], WOOD_D, 8)
    wrap(S, (x, -.115, z), (x, .080, z), .0178, lin("#5B4A5C"), 8, None, 7)
    S.pole([(x, -.172, z), (x, -.158, z), (x, -.140, z)], [.014, .0235, .0185], BRONZE_D, 8)
    S.pole([(x, .092, z), (x, .112, z)], [.0215] * 2, BRONZE, 8)
    n = 12
    ring = lambda y, r: np.stack([np.sin((np.arange(n) + .5) * 2 * math.pi / n) * r + x, np.full(n, y), np.cos((np.arange(n) + .5) * 2 * math.pi / n) * r + z], 1)
    S.pole([(x, .245, z), (x, .268, z), (x, .290, z)], [.024, .031, .025], IRON_D, 8)
    prof = [(.282, .026), (.292, .046), (.318, .060), (.365, .066), (.420, .074), (.452, .090), (.476, .106), (.488, .106)]
    S.shell([ring(y, r) for y, r in prof], lambda i, j: (BRONZE_D if i in (3,) else (lt(BRONZE, .12) if i >= 5 else (BRONZE if (i + j) % 3 else lt(BRONZE, .07)))), None, True, False)
    S.shell([ring(.488, .106), ring(.484, .092), ring(.430, .062), ring(.350, .050)], [lt(BRONZE, .18), BRONZE_D, DEEP], None, False, True, capcol=DEEP, flip=True)
    S.blob((x, .452, z), (.026, .030, .026), lin("#8C93A0"), 7, 5, None, smooth=False)
    S.pole([(x, .36, z), (x, .44, z)], [.006, .006], IRON_D, 5)
    for i in range(4):                   # four iron ribs that take the blow
        t = math.pi / 4 + i * math.pi / 2
        d = np.array([math.sin(t), 0, math.cos(t)])
        q = np.array([[x, y, z] + d * r for y, r in ((.268, .024), (.290, .056), (.330, .078), (.400, .088), (.452, .108), (.474, .118), (.470, .098), (.420, .068), (.340, .056))])
        w = np.array([d[2], 0, -d[0]])
        S.prism(q - w * .0065, w, .013, IRON)
        for y, r in ((.436, .1005),):                       # riveted through, and worn bright where they strike
            S.pole([np.array([x, y, z]) + d * r, np.array([x, y, z]) + d * (r + .0045)], [.0062, .0042], PALE, 5, up=(0, 1, 0))
        mark(S, np.array([x, .456, z]) + d * .1115, np.array([x, .474, z]) + d * .1190, .009, .012, d + [0, .1, 0], PALE)
    # what one sees near: a cast band of points round the waist, green where water has stood, dents in the lip, a cord over the grip
    at = lambda y, r, k, u=.5: np.array([math.sin((k + u + .5) * 2 * math.pi / n) * r + x, y, math.cos((k + u + .5) * 2 * math.pi / n) * r + z])
    side = lambda k, u=.5: np.array([math.sin((k + u + .5) * 2 * math.pi / n), -.12, math.cos((k + u + .5) * 2 * math.pi / n)])
    GREEN = lin("#5F8A78")
    for k in range(n):
        mark(S, at(.372, .0665, k), at(.412, .0722, k), .020, 0, side(k), lt(BRONZE, .16))
        if k % 3 == 1:
            mark(S, at(.455, .0905, k, .35), at(.424, .0745, k, .45), .013, 0, side(k), GREEN)
            mark(S, at(.330, .0615, k, .6), at(.302, .0535, k, .55), .010, 0, side(k), GREEN)
        if k % 4 == 0:
            mark(S, at(.4872, .1062, k, .3), at(.4772, .1052, k, .55), .010, .003, side(k) * [1, 0, 1], dk(BRONZE_D, .2))
    lacing(S, (x, -.108, z), (x, .072, z), .0178, lin("#B9A6A0"), 2, .0026, 5)
    S.pole([(x, .120, z), (x, .128, z)], [.0190] * 2, IRON_D, 8)
    for y0, y1, a in ((.140, .215, 40), (.165, .238, 170), (.135, .200, 285)):
        d = np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))])
        mark(S, np.array([x, y0, z]) + d * .0154, np.array([x, y1, z]) + d * .0163, .0040, 0, d, lt(WOOD_D, .25))
    return S, [("Bell", (x, .47, z))]


# ------------------------------------------------------------------ chest
def chest():
    """An old cache: silvered planks, iron bands eaten by frost, snow along the lid. The lid is its own node, hinged at the back."""
    W, D, H, L = .92, .56, .36, .20
    B, T = Sculpt(), Sculpt()
    wood = [lin("#6B4D3C"), lin("#785744"), lin("#5F4436"), lin("#71513F")]
    ins = lin("#54403A")
    # box: planked front, back and sides
    for k in range(3):
        y0, y1 = .03 + k * (H - .03) / 3, .03 + (k + 1) * (H - .03) / 3
        for s in (1, -1):
            B.block((0, (y0 + y1) / 2, s * (D / 2 - .014)), (W - .012, y1 - y0 - .004, .028), wood[(k + (s > 0)) % 4])
            B.block((s * (W / 2 - .014), (y0 + y1) / 2, 0), (.028, y1 - y0 - .004, D - .058), wood[(k + 2) % 4])
    B.block((0, .032, 0), (W - .03, .022, D - .03), wood[2])
    # dark inside, with something that catches the light
    i0 = B.add_v([[x, y, z] for y, k in ((H - .012, 1), (.12, 1)) for x, z in ((-W / 2 + .03, -D / 2 + .03), (W / 2 - .03, -D / 2 + .03), (W / 2 - .03, D / 2 - .03), (-W / 2 + .03, D / 2 - .03))])
    B.add_f([i0 + 7, i0 + 6, i0 + 5, i0 + 4], ins)
    for j in range(4):
        k = (j + 1) % 4
        q = [i0 + j, i0 + k, i0 + 4 + k, i0 + 4 + j]
        c = np.mean([B.v[a] for a in q], 0) * [1, 0, 1]
        nr = np.cross(B.v[q[1]] - B.v[q[0]], B.v[q[2]] - B.v[q[0]])
        B.add_f(q if nr @ -c > 0 else q[::-1], dk(ins, -.3))
    rg = rnd(5)
    cl = np.zeros((5, 7, 3))             # old cloth lying in it
    for i in range(5):
        for j in range(7):
            cl[i, j] = [(j / 6 - .5) * (W - .07), .15 + rg.uniform(0, .045), (i / 4 - .5) * (D - .07)]
    ids = B.add_v(cl.reshape(-1, 3))
    for i in range(4):
        for j in range(6):
            q = [ids + i * 7 + j, ids + (i + 1) * 7 + j, ids + (i + 1) * 7 + j + 1, ids + i * 7 + j + 1]
            B.add_f(q, lin("#5A3A44") if (i + j) % 2 else lin("#66434D"))
    for x, z, a in ((-.17, .05, 20), (.10, -.06, -35), (.24, .08, 60)):
        B.pole([(x, .195, z), (x + .05 * math.cos(a), .212, z + .05 * math.sin(a))], [.020, .014], BRASS, 6)
    # iron: corner posts, two bands, feet
    for sx in (1, -1):
        for sz in (1, -1):
            B.block((sx * (W / 2 - .016), H / 2 + .004, sz * (D / 2 - .012)), (.056, H - .006, .050), IRON_D)
            B.block((sx * (W / 2 - .040), .016, sz * (D / 2 - .036)), (.095, .032, .085), STEEL_D)
        for sz in (1, -1):
            B.block((sx * .235, H / 2 + .008, sz * (D / 2 + .002)), (.052, H - .02, .012), IRON_D)
            for y in ((.07, .19, .31) if sz > 0 else ()):
                B.block((sx * .235, y, sz * (D / 2 + .009)), (.016, .016, .010), PALE)
        B.pole([(sx * (W / 2 + .004), .245, -.085), (sx * (W / 2 + .042), .200, -.050), (sx * (W / 2 + .042), .200, .050), (sx * (W / 2 + .004), .245, .085)], [.0085] * 4, IRON_D, 4)
    B.block((0, H - .060, D / 2 + .006), (.120, .100, .016), STEEL, None, .004)
    B.block((0, H - .068, D / 2 + .016), (.018, .034, .006), DEEP)
    # lid: a five-sided vault, in the hinge's own frame
    hinge = np.array([0, H, -D / 2 + .012])
    prof = [(D / 2, 0), (D / 2 * .96, L * .48), (D / 2 * .52, L * .92), (-D / 2 * .52, L * .92), (-D / 2 * .96, L * .48), (-D / 2, 0)]
    at = lambda x, k, g=0.0: np.array([x, prof[k][1] + g * (1 if 0 < k < 5 else .0), prof[k][0] * (1 + g * 3)])
    for k in range(5):
        c = wood[(k + 1) % 4]
        q = [at(-W / 2, k), at(W / 2, k), at(W / 2, k + 1), at(-W / 2, k + 1)]
        i0 = T.add_v(q)
        nr = np.cross(q[1] - q[0], q[2] - q[0])
        o = np.mean(q, 0) - [0, L * .3, 0]
        T.add_f([i0, i0 + 1, i0 + 2, i0 + 3] if nr @ o > 0 else [i0 + 3, i0 + 2, i0 + 1, i0], c)
        i0 = T.add_v([v * [.94, .84, .90] for v in q])
        T.add_f([i0, i0 + 1, i0 + 2, i0 + 3] if nr @ o < 0 else [i0 + 3, i0 + 2, i0 + 1, i0], ins)
    for s in (1, -1):
        e = [at(s * W / 2, k) for k in range(6)]
        i0 = T.add_v(e)
        nr = np.cross(e[1] - e[0], e[2] - e[0])
        f = [i0 + k for k in range(6)]
        T.add_f(f if nr[0] * s > 0 else f[::-1], wood[0])
        e = [v * [.94, .84, .90] for v in e]
        i0 = T.add_v(e)
        f = [i0 + k for k in range(6)]
        T.add_f(f if nr[0] * s < 0 else f[::-1], ins)
    for q in ([[-W / 2, 0, D / 2], [W / 2, 0, D / 2], [W * .47, 0, D * .45], [-W * .47, 0, D * .45]], [[-W / 2, 0, -D / 2], [-W * .47, 0, -D * .45], [W * .47, 0, -D * .45], [W / 2, 0, -D / 2]],
              [[W / 2, 0, D / 2], [W / 2, 0, -D / 2], [W * .47, 0, -D * .45], [W * .47, 0, D * .45]], [[-W / 2, 0, D / 2], [-W * .47, 0, D * .45], [-W * .47, 0, -D * .45], [-W / 2, 0, -D / 2]]):
        i0 = T.add_v(q)
        nr = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        T.add_f([i0, i0 + 1, i0 + 2, i0 + 3] if nr[1] < 0 else [i0 + 3, i0 + 2, i0 + 1, i0], wood[2])
    for x, w in ((-.235, .052), (.235, .052), (-W / 2 + .010, .050), (W / 2 - .010, .050)):
        g = np.array([[np.array([x + u * w / 2, prof[k][1] + (.010 if 0 < k < 5 else .002), prof[k][0] * 1.03]) for u in (-1, 1)] for k in range(6)])
        T.sheet(g, IRON_D, .012, ref=(x, -.1, 0))
        for k in (0,):
            m = (g[k].mean(0) + g[k + 1].mean(0)) / 2
            T.block(m + xf.unit(m * [0, 1, 1]) * .003, (.017, .017, .017), PALE)
    T.block((0, -.008, D / 2 + .016), (.074, .092, .014), IRON, None, .004)                       # hasp
    T.torus((0, -.030, D / 2 + .030), .021, .021, .005, STEEL_D, 6, 3, xf.rx(90))
    sn = np.zeros((4, 9, 3))             # snow that has lain a long time
    for i in range(4):
        for j in range(9):
            u, v = j / 8 - .5, i / 3 - .5
            e = 1 if 0 < i < 3 and 0 < j < 8 else 0
            sn[i, j] = [u * (W - .03 - .05 * abs(v) * (j % 2)), L * .92 + .006 + e * (.020 + .014 * rg.uniform()), v * D * (.46 + .10 * rg.uniform())]
    T.sheet(sn, lin("#D9DEE8"), .010, ref=(0, -1, 0), top=True, inner=lin("#B9C2D4"))
    return B, [("Lid", hinge, T, [0, 0, -hinge[2]])] + [(n, np.zeros(3), f(), np.zeros(3)) for n, f in SHUT.items()], []


# ------------------------------------------------------------------ how a chest is shut: four nodes, of which the game shows one
FRONT = [(.575, .040), (.560, .130), (.470, .276), (.375, .300), (.300, .302), (.215, .300)]          # height and depth of the shut chest, from the snow on the lid down past the lock


def shut_ice():
    """A crust of old ice poured over lid and lock, with icicles off the edge of the lid."""
    S = Sculpt()
    rg = rnd(11)
    ICE = [lin(c) for c in ("#528F98", "#66A3A4", "#427E8D", "#84BDB8")]
    C, R = 10, len(FRONT)
    g = np.zeros((R, C, 3))
    for j in range(C):
        u = (j / (C - 1) - .5) * 2
        end = 1 - .30 * abs(u) ** 2 - .16 * (j % 3 == 1)          # how far down it ran: farthest over the lock
        for i in range(R):
            k = i / (R - 1) * end * (R - 1)
            y, z = (np.interp(k, range(R), [q[n] for q in FRONT]) for n in (0, 1))
            full = .5 + .5 * math.sin(math.pi * min(i + .6, R - 1) / R)
            g[i, j] = [u * (.415 - .05 * (i == 0) - .03 * (i % 2)) + rg.uniform(-.016, .016), y + .010 * full + rg.uniform(-.004, .006), z + .022 * full + rg.uniform(-.003, .012)]
    S.sheet(g, lambda i, j: ICE[int(rg.randint(4))], .024, inner=ICE[2], ref=(0, .1, -.4))
    for x, l, r in ((-.36, .17, .018), (-.29, .08, .012), (-.20, .13, .015), (-.115, .19, .019), (.13, .15, .017), (.21, .09, .012), (.29, .20, .020), (.37, .12, .015)):
        z = .296 + rg.uniform(0, .012)
        S.pole([(x, .385, z - .012), (x + .003, .372 - l * .45, z), (x + rg.uniform(-.006, .006), .372 - l, z)], [r, r * .62, .0015], ICE[int(rg.randint(4))], 4)
    return S


def shut_lock():
    """A heavy padlock in the hasp, and a chain from both ends of the lid that is held by it."""
    S = Sculpt()
    z = .322
    S.block((0, .196, z), (.128, .112, .050), IRON, None, .010)
    S.block((0, .196, z + .026), (.092, .076, .006), IRON_D)
    S.block((0, .200, z + .031), (.016, .032, .006), DEEP)
    for x in (-.050, .050):
        S.block((x, .238, z + .004), (.024, .016, .056), IRON_D)
    S.pole([(-.038, .245, z), (-.038, .300, z), (-.022, .326, z), (.022, .326, z), (.038, .300, z), (.038, .245, z)], [.0105] * 6, STEEL_D, 4)
    for s in (1, -1):
        a, b = np.array([s * .400, .474, .284]), np.array([s * .030, .318, z + .002])
        S.block(a + [0, 0, -.004], (.046, .046, .022), IRON_D, xf.rx(-12))
        d, n = b - a, 5
        for k in range(n):          # every other link stands on its edge
            c = a + d * (k + .5) / n + [0, -.040 * math.sin(math.pi * (k + .5) / n), 0]
            t = xf.unit(d + [0, -.040 * math.pi * math.cos(math.pi * (k + .5) / n), 0])
            o = xf.unit(np.cross(t, [0, 0, 1]))
            o = o if k % 2 else np.array([0, 0, 1.0])
            l, w = np.linalg.norm(d) / n * .66, .017
            c = c + [0, 0, .010]
            ring = [c + t * l * p + o * w * q for p, q in (((-1, 0), (0, .8), (1, 0), (0, -.8)) if k % 2 else ((-1, 0), (-.5, 1), (.5, 1), (1, 0), (.5, -1), (-.5, -1)))]
            S.pole(ring[:len(ring) // 2 + 1], [.0062] * (len(ring) // 2 + 1), STEEL_D if k % 2 else IRON, 3, None, False, False)
            S.pole(ring[len(ring) // 2:] + ring[:1], [.0062] * (len(ring) - len(ring) // 2 + 1), STEEL_D if k % 2 else IRON, 3, None, False, False)
    return S


# strokes of a glyph in a square of 1 by 1, as ends of lines
GLYPH = [[(.5, 0, .5, 1), (.5, 1, .9, .7), (.5, .68, .9, .38)], [(.15, 0, .5, 1), (.5, 1, .85, 0), (.3, .42, .7, .42)], [(.5, 0, .5, 1), (.1, .62, .5, .95), (.9, .62, .5, .95), (.2, .18, .8, .18)],
         [(.5, 0, .1, .5), (.1, .5, .5, 1), (.5, 1, .9, .5), (.9, .5, .5, 0)], [(.2, 0, .2, 1), (.2, 1, .8, .55), (.8, .55, .2, .3)], [(.15, 1, .85, 0), (.85, 1, .15, 0), (.5, .5, .5, 1)]]


def shut_runes():
    """Glyphs cut into the slope and the edge of the lid, with a pale light in the cut."""
    S = Sculpt()
    GLOW, CUT = lin("#A9EBDD"), lin("#2C3436")

    def write(n, x, lo, hi, size):
        """Glyph n between the points lo and hi (height, depth) of the lid, its middle at x."""
        o, up = np.array([x, lo[0], lo[1]]), np.array([0, hi[0] - lo[0], hi[1] - lo[1]])
        l = np.linalg.norm(up)
        up = up / l
        out = np.cross([1.0, 0, 0], up)
        o = o + up * (l - size) / 2
        for a, b, c, d in GLYPH[n]:
            p, q = (o + np.array([1.0, 0, 0]) * (u - .5) * size * .80 + up * v * size for u, v in ((a, b), (c, d)))
            t = xf.unit(q - p)
            s = np.cross(out, t)
            for w, e, h, col, em in ((.0125, .008, .0030, CUT, 0), (.0062, .002, .0052, GLOW, .85)):
                i = S.add_v([p - t * e - s * w + out * h, q + t * e - s * w + out * h, q + t * e + s * w + out * h, p - t * e + s * w + out * h])
                S.add_f([i, i + 1, i + 2, i + 3], col, 0, em)
    for n, x in ((0, -.375), (1, -.125), (3, 0), (2, .125), (4, .375)):
        write(n, x, (.460, .272), (.542, .152), .118)
    for n, x in ((5, -.365), (2, -.165), (4, -.090), (0, .090), (5, .165), (1, .365)):
        write(n, x, (.372, .2815), (.448, .2715), .062)
    return S


def shut_hum():
    """Dark crystals that have grown through the wood, violet where they are split."""
    S = Sculpt()
    DARK, VIO = lin("#2B2440"), lin("#A06CFF")
    SPLIT = lin("#4A3A33")
    for k, (c, d, l, r) in enumerate((((-.31, .520, .070), (-.42, 1, .30), .42, .074), ((.13, .500, .180), (.18, .85, .72), .34, .062), ((.445, .330, .110), (1, .62, .22), .30, .056), ((-.125, .200, .272), (-.30, .30, 1), .28, .052))):
        c, d = np.array(c), xf.unit(np.array(d, float))
        f0 = len(S.f)
        crystal(S, c, d, r, l, DARK, 0, 5, 20 + k)
        for i in range(f0, len(S.f)):          # one plane in four lets the inside through, and all of them near the root
            ix, cs, es, sg = S.f[i]
            m = np.mean([S.v[j] for j in ix], 0)
            cs = [DARK if (i - f0) % 3 else lt(DARK, .10)] * len(ix)
            if (i - f0) % 4 == 1:
                cs, es = [VIO] * len(ix), [.62] * len(ix)
            S.f[i] = (ix, cs, es, sg)
        e = xf.unit(np.cross(d, [0, 0, 1.0]) + 1e-3)
        f1 = len(S.f)
        crystal(S, c + e * r * 1.1 + d * l * .02, xf.unit(d + e * .55), r * .62, l * .60, VIO, .55, 4, 40 + k)
        for i in range(f1, len(S.f)):
            ix, cs, es, sg = S.f[i]
            S.f[i] = (ix, [VIO if (i - f1) % 3 else dk(VIO, .30)] * len(ix), es, sg)
        crystal(S, c - e * r * 1.0 - d * l * .02, xf.unit(d - e * .75), r * .46, l * .40, DARK, 0, 4, 60 + k)
        f = np.cross(e, d)
        for a in range(5):          # the planks stand up in splinters round it
            q = e * math.cos(a * 1.2566 + k) + f * math.sin(a * 1.2566 + k)
            S.pole([c + q * r * 1.05 - d * .03, c + q * r * 1.75 + d * .034], [.013, .002], SPLIT if a % 2 else lt(SPLIT, .12), 3)
    return S


SHUT = {"Ice": shut_ice, "Lock": shut_lock, "Runes": shut_runes, "Hum": shut_hum}


# ------------------------------------------------------------------ Orm's lamp
LAMP_BUTT = -1.12        # metres from the fist down to the ground


def lamp_staff():
    """The Wayfarer's staff: crooked birch, a ring of birch bound with leather at its head, and the amber stone that hangs in it on its own bone."""
    x, z = SEAT[0], SEAT[2]
    c, R0 = np.array([x, .672, z]), .134                       # the ring, seen full from the front
    hang = c + [.006, R0 - .020, 0]
    sk = Skel([("root", None), ("stone", "root")], {"root": (0, 0, 0), "stone": hang})
    S = Sculpt()
    R, L = {"root": 1.0}, {"stone": 1.0}
    p = [(x, LAMP_BUTT, z), (x + .010, -.84, z + .008), (x - .008, -.55, z - .010), (x + .003, -.28, z + .003), (x, -.10, z), (x, .10, z), (x - .010, .26, z - .008), (x + .012, .40, z - .004), (x - .004, .535, z)]
    birch(S, p, [.0205, .0255, .0245, .0250, .0180, .0180, .0245, .0245, .0225], 9, 6, R)
    S.pole([(x, LAMP_BUTT - .010, z), (x + .002, LAMP_BUTT + .060, z + .001)], [.0180, .0275], HIDE_D, 6, R)
    for y, dx in ((-.62, -.005), (.30, -.006)):                 # stubs of lost branches
        a = np.array([x + dx, y, z])
        S.pole([a, a + [.030 * (1 if y < 0 else -1), .020, .012]], [.012, .009], BARKM, 5, R)
    wrap(S, (x, -.105, z), (x, .090, z), .0205, HIDE_D, 7, R, 4)
    wrap(S, (x - .009, .225, z - .008), (x - .004, .295, z - .008), .0275, HIDE, 6, R, 2)
    wrap(S, (x + .004, -.300, z + .003), (x + .001, -.375, z), .0275, HIDE, 6, R, 2)
    # eight pieces of birch, each a little off the circle, leather over every second joint
    n = 9
    ring = [c + np.array([math.sin(t) * R0 * k, -math.cos(t) * R0 * k, 0]) for t, k in ((2 * math.pi * i / n, (1.0, 1.05, .97, 1.04, 1.0, .98, 1.05, .98, 1.04)[i]) for i in range(n))]
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        e = (b - a) * .06
        S.pole([a - e, (a + b) / 2 + xf.unit((a + b) / 2 - c) * .006, b + e], [.0240, .0265, .0230], BIRCH if i % 3 else mix(BIRCH, BIRCH_D, .4), 6, R)
        m = (a + b) / 2 + xf.unit((a + b) / 2 - c) * .006
        if i in (2, 6):          # dark bark that never came off
            S.pole([m - e * 2.6, m + e * 2.6], [.0272, .0272], mix(BIRCH_D, BARKM, .5), 6, R)
    for i, k in ((1, 1), (3, 1), (7, 1), (8, 1)):
        t = xf.unit(np.cross([0, 0, 1.0], ring[i] - c))
        S.pole([ring[i] - t * .016, ring[i] - t * .004, ring[i] + t * .008, ring[i] + t * .018], [.0285, .0315, .0310, .0280], HIDE, 6, R)
    wrap(S, c + [-.002, -R0 - .055, 0], c + [0, -R0 + .012, 0], .0300, HIDE_D, 6, R, 2)
    top = c + [.004, R0, 0]
    S.pole([top + [-.020, -.006, 0], top + [.014, .006, 0]], [.0300, .0300], HIDE_D, 7, R)
    S.pole([top + [-.028, -.002, .004], top + [.022, .022, .004], top + [.064, .038, .002], top + [.098, .064, .0]], [.0170, .0165, .0135, .0110], BARKM, 6, R)      # the broken twig
    S.pole([top + [.058, .036, .002], top + [.074, .014, .010]], [.0085, .0060], BARKM, 5, R)
    # the stone, faceted like a drop, in a small claw on a leather loop
    S.pole([hang + [0, .012, 0], hang + [0, -.034, 0]], [.0045, .0045], HIDE_D, 4, L)
    S.pole([hang + [0, -.026, 0], hang + [0, -.040, 0], hang + [0, -.048, 0]], [.007, .013, .010], BRASS, 6, L)
    f0 = len(S.f)
    rr = lambda y, r, ph: np.stack([np.sin((np.arange(6) + ph) * math.pi / 3) * r, np.full(6, float(y)), np.cos((np.arange(6) + ph) * math.pi / 3) * r * .82], 1) + hang
    amber = (lin("#DE8522"), lin("#F0A83E"), lin("#B95A16"), lin("#E99630"))
    S.shell([rr(-.042, .012, 0), rr(-.070, .036, 0), rr(-.106, .040, .5), rr(-.158, .006, .5)], lambda i, j: amber[(i * 3 + j) % 4], L, True, True, capcol=amber[2])
    for i in range(f0, len(S.f)):
        a, b, _, e = S.f[i]
        S.f[i] = (a, b, [.34 + .22 * ((i * 7) % 3) / 2] * len(a), e)
    return sk, S, {}, [("Flame", "stone", (0, -.098, 0))]


def lantern():
    """The hand lantern of the relics sheet: iron gone rusty, a waist of glass behind crossed wires, a turned grip on the bail. It hangs from the fist, so in the
    hand's axes it hangs along -X (palm down, the back of the hand is up); all of it is on the bone `swing`, which turns about the bail."""
    o = SEAT * [-1, 1, 1]
    M = np.array([[0, 1.0, 0], [1, 0, 0], [0, 0, -1]])          # columns are where x (along the bail), y (up) and z (depth) of the upright lantern go
    sk = Skel([("root", None), ("swing", "root")], {"root": (0, 0, 0), "swing": o})
    S = Sculpt()
    W = {"swing": 1.0}
    RUST, IR, IR_L = lin("#7A4A33"), lin("#4F4F53"), lin("#6B6A6B")
    n = 10
    ring = lambda y, r, k=n: np.stack([np.sin((np.arange(k) + .5) * 2 * math.pi / k) * r, np.full(k, float(y)), np.cos((np.arange(k) + .5) * 2 * math.pi / k) * r], 1)
    worn = lambda i, j: RUST if (i * 5 + j * 3) % 7 == 0 else (IR_L if (i + j) % 3 == 0 else IR)
    # cap, chimney and shoulder in one stack
    S.shell([ring(-.052, .010), ring(-.060, .017), ring(-.070, .010)], IR_L, W, True, False)
    S.shell([ring(-.068, .018), ring(-.082, .047), ring(-.090, .047), ring(-.092, .030), ring(-.108, .032)], worn, W, True, False)
    S.shell([ring(-.106, .036), ring(-.116, .049), ring(-.142, .055), ring(-.150, .080), ring(-.166, .082), ring(-.168, .050)], worn, W, True, True)
    # glass, brightest round the flame
    f0 = len(S.f)
    warm = (lin("#EDB45E"), lin("#F7CE85"), lin("#DE9540"))
    S.shell([ring(-.166, .046), ring(-.196, .060), ring(-.234, .064), ring(-.272, .058), ring(-.292, .048)], lambda i, j: warm[1] if i in (1, 2) and j % 2 else warm[0] if i in (1, 2) else warm[2], W)
    for i in range(f0, len(S.f)):
        a, b, _, e = S.f[i]
        r = (i - f0) // n
        S.f[i] = (a, b, [(.40, .66, .72, .48)[min(r, 3)]] * len(a), e)
    # foot
    S.shell([ring(-.288, .050), ring(-.290, .074), ring(-.302, .076), ring(-.306, .066), ring(-.330, .088), ring(-.334, .096), ring(-.352, .096)], worn, W, True, True)
    # the two tubes, their ears, and the bail with its turned grip
    for s in (1, -1):
        S.pole([(s * .066, -.140, 0), (s * .098, -.156, 0), (s * .106, -.200, 0), (s * .104, -.262, 0), (s * .080, -.312, 0)], [.0095, .0105, .0095, .0095, .0095], IR, 5, W)
        S.pole([(s * .080, -.134, 0), (s * .108, -.134, 0)], [.011, .011], RUST, 6, W)
        S.pole([(s * .097, -.134, 0), (s * .103, -.096, 0), (s * .090, -.044, 0), (s * .060, -.012, 0), (s * .036, 0, 0)], [.0058] * 5, IR_L, 4, W)
    S.pole([(-.044, 0, 0), (-.036, 0, 0), (0, 0, 0), (.036, 0, 0), (.044, 0, 0)], [.0095, .0125, .0145, .0125, .0095], WOOD_D, 7, W)
    # wires: a cross on each of the four sides, held by a hoop at the waist
    for a in (0, 90, 180, 270):
        d = lambda t, y, r: np.array([math.sin(math.radians(a + t)) * r, y, math.cos(math.radians(a + t)) * r])
        for k in (1, -1):
            S.pole([d(-36 * k, -.168, .068), d(0, -.230, .0725 + .002 * k), d(36 * k, -.290, .068)], [.0036] * 3, RUST if k > 0 else IR, 3, W)
    S.v = [M @ np.asarray(v, float) + o for v in S.v]
    t = np.linspace(0, 2.4, 25)
    a = 2 * np.pi * t / 2.4
    cl = {"swing": dict(t=t, loop=True, rot={"swing": np.array([xf.ry(5.0 * math.sin(x + .9)) @ xf.rz(2.0 * math.sin(x - .4)) for x in a])}, pos={})}
    return sk, S, cl, [("Flame", "swing", tuple(M @ np.array([0, -.236, 0])))]


STATIC = {"arrow": arrow, "bolt": bolt, "frost_staff": frost_staff, "axe": axe, "shield": shield, "bell_mace": bell_mace, "short_sword": short_sword}
SKINNED = {"short_bow": short_bow, "crossbow": crossbow, "lamp_staff": lamp_staff, "lantern": lantern}
