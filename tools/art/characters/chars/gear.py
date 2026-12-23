"""The glider and the weapons."""
import math
import numpy as np
from . import xf
from .rig import Skel
from .parts import *
from .pose import BAR, BAR_R

BIRCH, BIRCH_D, BARKM = lin("#BDB3AA"), lin("#958A83"), lin("#453C40")
CLOTH, CLOTH_D = lin("#C6B699"), lin("#A8977C")
DYE, DYE_D = lin("#94503F"), lin("#74392F")
CORD = lin("#4A3832")


# ------------------------------------------------------------------ the glider
LEVEL = 20.0         # chest pitch of the `hang` clip: with it the sail flies level
WB = [("root", None), ("frame", "root"), ("grip", "frame")] + [x for s in "lr" for x in (
    ("wing_%s_1" % s, "frame"), ("wing_%s_2" % s, "wing_%s_1" % s), ("wing_%s_3" % s, "wing_%s_2" % s),
    ("belly_%s_1" % s, "wing_%s_1" % s), ("belly_%s_2" % s, "wing_%s_2" % s), ("hem_%s_1" % s, "wing_%s_1" % s), ("hem_%s_2" % s, "wing_%s_2" % s), ("ribbon_%s" % s, "wing_%s_3" % s))]


# ------------------------------------------------------------------ weapons
STEEL, STEEL_D, PALE = lin("#545B6B"), lin("#373C49"), lin("#B4AFAC")
WOOD, WOOD_D = lin("#7C4230"), lin("#59302A")


def bar(S, z0, z1, prof0, prof1, col, w=None):
    """Prism along Z between two outlines [(x, y)]."""
    a = np.array([[x, y, z0] for x, y in prof0])
    b = np.array([[x, y, z1] for x, y in prof1])
    s0 = S.mark()
    S.shell([a, b], col, w, True, True)
    return s0


class Worked(Sculpt):
    """A weapon with parts that move. Whatever is hidden inside it at rest carries a weight "#away" beside its bone: it is shaded as if it lay by itself,
    or it would come out as dark as it was in there. A weight "#cut" marks the corners of an opening: they take the shade of the plane they were cut from."""

    def bake(self, **k):
        v0, n = self.v, 0
        self.v = [p + [0, 9.0, 0] if "#away" in w else p for p, w in zip(self.v, self.w)]
        p, nr, c, tri, w = super().bake(**k)
        self.v = v0
        p, c = np.array(p, float), np.array(c, float)
        away, cut = (np.array([m in x for x in w]) for m in ("#away", "#cut"))
        p[away, 1] -= 9.0
        for i in np.nonzero(cut)[0]:                     # between the two ends of the same edge
            q = np.nonzero(~cut & (np.abs(p[:, :2] - p[i, :2]).max(1) < .0015) & (nr @ nr[i] > .999))[0]
            a, b = q[p[q, 2].argmin()], q[p[q, 2].argmax()]
            u = (p[i, 2] - p[a, 2]) / (p[b, 2] - p[a, 2])
            c[i, :3] = c[a, :3] * (1 - u) + c[b, :3] * u
        return p, nr, c, tri, [{b: x for b, x in d.items() if b[0] != "#"} for d in w]


def ramp(t, *k):
    """A sum of eased steps: (height, from, to), ..."""
    return sum(h * xf.sm(a, b, t) for h, a, b in k)


def track(t, keys):
    """keys: [(second, (x, y, z))]"""
    return np.stack([xf.pchip([a for a, _ in keys], [b[i] for _, b in keys], t) for i in range(3)], -1)


GONE = .001                     # the size of a part that is not to be seen


def octo(cy, rx, ry, c=.35):
    return [(rx, cy - ry * (1 - c)), (rx, cy + ry * (1 - c)), (rx * (1 - c), cy + ry), (-rx * (1 - c), cy + ry), (-rx, cy + ry * (1 - c)), (-rx, cy - ry * (1 - c)), (-rx * (1 - c), cy - ry), (rx * (1 - c), cy - ry)]


# The launcher's charge is a glowing bar across the body; its two ends are the windows in the sides. The left hand pulls the burnt-out one, throws it off,
# takes another from the belt, pushes it home and slaps it. All in the weapon's axes, so that the hand can go along.
GL_T, GL_FIRE = 1.1, .12
GL_GRAB, GL_OUT, GL_OFF, GL_TAKE, GL_IN, GL_SLAP = .17, .28, .34, .52, .82, .92          # seconds: fingers on it, clear of the body, let go, the new one in the hand, home, the slap
GL_C = np.array([0, .058, .060])
GL_BELT = np.array([.085, -.215, -.050])                # where the new one comes from, about the left hip


def gl_spent(t):
    """How far the burnt-out bar is from its seat."""
    t = np.asarray(t, float)
    out = track(t, [(0, (0, 0, 0)), (GL_GRAB, (0, 0, 0)), (GL_OUT, (.115, .004, 0)), (GL_OFF, (.185, -.012, .030)), (2, (.185, -.012, .030))])
    u = np.clip(t - GL_OFF, 0, .13)[..., None]
    return out + u * [1.7, .2, .5] - 4.9 * u ** 2 * [0, 1, 0]


def gl_fresh(t):
    """How far the new one is from its seat."""
    return track(np.asarray(t, float), [(0, GL_BELT), (GL_TAKE, GL_BELT), (.63, (.170, -.080, .010)), (.71, (.125, .0, 0)), (.74, (.110, 0, 0)), (GL_IN, (.010, 0, 0)), (GL_SLAP - .034, (.010, 0, 0)), (GL_SLAP, (0, 0, 0)), (2, (0, 0, 0))])


def launcher():
    """Short burst weapon: chunky, dark, a warm charge window in the side."""
    S = Worked()
    own = []                                             # (from corner, to corner, bone)

    def of(bone, a):
        own.append((a, S.mark(), bone))
    # grip leans back, thumb rest
    S.block((0, -.045, -.004), (.034, .105, .046), LEA_D, xf.rx(14), .008)
    S.block((0, -.098, -.018), (.040, .018, .054), STEEL_D, xf.rx(14), .004)
    bar(S, -.135, .19, octo(.052, .036, .046), octo(.055, .040, .050), STEEL)
    bar(S, -.175, -.135, octo(.050, .028, .038), octo(.052, .036, .046), STEEL_D)
    bar(S, .19, .225, octo(.055, .040, .050), octo(.052, .031, .036), PALE)
    m = S.mark()
    bar(S, .225, .345, octo(.052, .027, .031), octo(.052, .027, .031), STEEL_D)
    bar(S, .345, .385, octo(.052, .036, .040), octo(.052, .032, .036), STEEL)
    # mouth
    S.shell([np.array([[x, y, .3852] for x, y in octo(.052, .024, .027)]), np.array([[x, y, .33] for x, y in octo(.052, .018, .020)])], lin("#1D1F28"), None, False, True, flip=True)
    of("sleeve", m)
    for s in (1, -1):
        m = S.mark()
        S.block((s * .039, .058, .06), (.008, .036, .115), STEEL_D, None, .003)
        for i in range(3):
            i0 = S.add_v([[s * .0445, .044, .015 + i * .036], [s * .0445, .072, .015 + i * .036], [s * .0445, .072, .041 + i * .036], [s * .0445, .044, .041 + i * .036]])
            f = [i0, i0 + 1, i0 + 2, i0 + 3]
            S.add_f(f if s > 0 else f[::-1], lin("#F08A4B"), 0, .75)
        of("charge", m)
        S.block((s * .040, .030, -.075), (.008, .022, .05), PALE, None, .002)
    # rear stock stub, top rail and sight, fore grip, trigger guard
    S.block((0, .040, -.190), (.038, .072, .070), WOOD, None, .010, (1, .8))
    S.block((0, .108, .03), (.020, .014, .17), STEEL_D, None, .003)
    S.block((0, .124, -.035), (.026, .022, .016), STEEL_D, None, .002)
    S.block((0, .109, .150), (.012, .036, .014), EMBER)
    S.block((0, -.008, .235), (.046, .048, .11), WOOD, None, .012)
    S.pole([(0, .006, .022), (0, -.038, .030), (0, -.042, .062), (0, .004, .080)], [.005] * 4, STEEL_D, 4)
    S.pole([(0, .004, .046), (0, -.024, .040)], [.005, .003], STEEL_D, 4)
    S.pole([(-.030, .098, -.14), (-.046, .070, -.155), (-.046, .030, -.150)], [.006] * 3, LEA, 4)
    # what is only seen while it is loaded: the hole through the body, the bar that glows, and the one that no longer does
    for s in (1, -1):
        x = lambda z: s * (.0366 + .004 * (z + .135) / .325)
        i0 = S.add_v([[x(z), y, z] for y, z in ((.042, .006), (.074, .006), (.074, .114), (.042, .114))])
        f = [i0, i0 + 1, i0 + 2, i0 + 3]
        S.add_f(f if s > 0 else f[::-1], lin("#14161D"))
    m = S.mark()
    S.box(GL_C, (.070, .030, .110), lin("#F08A4B"), em=.6)
    for z in (-.018, .018):
        S.block(GL_C + [0, 0, z], (.072, .033, .007), STEEL_D)
    S.weigh(m, {"charge": 1.0, "#away": 1.0})
    of("", m)
    m = S.mark()
    S.block(GL_C, (.066, .029, .108), STEEL_D)
    for s in (1, -1):
        S.block(GL_C + [s * .0385, 0, 0], (.007, .035, .113), STEEL_D)
        for i in range(3):
            i0 = S.add_v([[s * .0424, y, z + i * .036] for y, z in ((.044, .015), (.072, .015), (.072, .041), (.044, .041))])
            f = [i0, i0 + 1, i0 + 2, i0 + 3]
            S.add_f(f if s > 0 else f[::-1], lin("#5B4A45"))
    S.weigh(m, {"spent": 1.0, "#away": 1.0})
    of("", m)
    done = np.zeros(S.mark(), bool)
    for a, b, bone in own:
        done[a:b] = True
        for i in range(a, b if bone else a):
            S.w[i] = {bone: 1.0}
    for i in np.nonzero(~done)[0]:
        S.w[i] = {"root": 1.0}
    sk = Skel([("root", None), ("sleeve", "root"), ("charge", "root"), ("spent", "root")], {"root": (0, 0, 0), "sleeve": (0, .052, .30), "charge": GL_C, "spent": GL_C})
    F = int(round(GL_T * 30)) + 1
    t = np.arange(F) / 30.0
    size = lambda k: np.repeat(np.where(k, 1.0, GONE)[:, None], 3, 1)
    tip = np.clip(t - GL_OFF, 0, .13) * 900                                  # it tumbles as it falls
    load = dict(t=t, loop=False, rot={"spent": xf.rx(np.where(t < 1.0, tip, 0))}, pos={"spent": GL_C + np.where((t < 1.0)[:, None], gl_spent(t), 0), "charge": GL_C + gl_fresh(t)},
                scale={"spent": size((t < GL_OFF + .14) | (t > 1.03)), "charge": size((t < .01) | (t > GL_TAKE - .001))})
    load["pos"]["charge"][0] = GL_C
    t = np.array([0, .02, .035, .07, .10, GL_FIRE])
    back = np.stack([0 * t, 0 * t, -np.array([0, .030, .034, .016, .004, 0])], -1)
    return sk, S, {"reload": load, "fire": dict(t=t, loop=False, rot={}, pos={"sleeve": sk.J["sleeve"] + back})}, [("Muzzle", None, (0, .052, .392))]


# The rifle's bolt: a rod in the receiver with a crooked handle on the right. It turns up, comes back with the cover of the port, goes home and turns down.
RF_T, RF_RT = .80, 5 / 3.0
RF_AXIS, RF_KNOB = np.array([0, .060, 0]), np.array([-.056, .030, .002])
RF_LIFT, RF_BACK = 66.0, .078
RF_PORT = (.036, .114)                                     # the opening on top and right, along z
RF_STACK = np.array([-.004, .0525, .075])               # middle of the four rounds in the magazine
RF_BELT = np.array([-.080, -.195, -.095])               # where the hand finds the next four
RF_EJECT, RF_TAKE, RF_PRESS = .42, .66, (1.06, 1.20)      # seconds: the case flies (cycle); rounds in the hand, pressed in (reload)
RF_MOVES = {"cycle": dict(lift=((1, .24, .31), (-1, .60, .68)), back=((1, .30, .42), (-1, .47, .60))),
            "reload": dict(lift=((1, .18, .26), (-1, 1.43, 1.52)), back=((1, .26, .40), (-1, 1.31, 1.44)))}


def rf_bolt(t, clip):
    """Degrees the bolt is turned up and metres it is drawn back, t seconds into `cycle` or `reload`."""
    m = RF_MOVES[clip]
    return RF_LIFT * ramp(t, *m["lift"]), RF_BACK * ramp(t, *m["back"])


def rf_knob(t, clip):
    """Where the knob of the handle is, in the rifle's axes."""
    a, b = rf_bolt(t, clip)
    return RF_AXIS + xf.mv(xf.rz(-a), RF_KNOB - RF_AXIS) - np.stack([0 * b, 0 * b, b], -1)


def rf_rounds(t):
    """The four rounds during `reload`: where their middle is, and how far their points hang down (degrees)."""
    t = np.asarray(t, float)
    a, b = RF_PRESS
    p = track(t, [(0, RF_BELT), (RF_TAKE, RF_BELT), (.82, (-.105, .045, .010)), (.96, RF_STACK + [-.014, .092, -.004]), (a, RF_STACK + [0, .066, 0]), (b, RF_STACK), (3, RF_STACK)])
    return p, xf.pchip([0, RF_TAKE, .84, .98, 3], [62, 62, 24, 0, 0], t)


def cartridge(S, c, w, spent=False):
    """Brass and lead, or the brass alone."""
    c = np.asarray(c, float)
    if spent:
        S.pole([c - [0, 0, .018], c + [0, 0, .018]], [.0058, .0055], BRASS, 5, w)
    else:
        S.pole([c - [0, 0, .028], c + [0, 0, .008], c + [0, 0, .014], c + [0, 0, .029]], [.0056, .0054, .0042, .0012], [BRASS, BRASS, lin("#B4775A"), lin("#B4775A")], 5, w)


class Rifle(Worked):
    def finish(self, **k):
        """Cuts the port after the planes have their colour, so that the receiver looks as it did. What was cut out is the cover that goes with the bolt."""
        super().finish(**k)
        z0, z1 = RF_PORT
        keep, out = [], {"#cut": 1.0, "root": 1.0}
        for f in self.f:
            p = np.array([self.v[i] for i in f[0]])
            n = xf.unit(np.cross(p[1] - p[0], p[2] - p[0]))
            on = len(p) == 4 and abs(p[:, 2].min() + .02) < 1e-6 and abs(p[:, 2].max() - .165) < 1e-6 and (n[1] > .9 or n[0] < -.9 or n[0] < -.3 and n[1] > .3)
            if not on:
                keep.append(f)
                continue
            for a, b in ((-.02, z0), (z0, z1), (z1, .165)):
                mid = a == z0
                # the cover lies a hair over its neighbours and laps them, or the dark under it would show as a line
                q = [np.array([x * 1.03, .052 + (y - .052) * 1.03, z0 - .001 if z < 0 else z1 + .001]) if mid else np.array([x, y, a if z < 0 else b]) for x, y, z in p]
                i0 = self.add_v(q)
                for i in range(4):
                    self.w[i0 + i] = {"#cut": 1.0, "bolt": 1.0} if mid else out if q[i][2] in (z0, z1) else {"root": 1.0}
                keep.append(([i0, i0 + 1, i0 + 2, i0 + 3], list(f[1]), f[2], f[3]))
        self.f = keep
        ring = [(-.023, .0312), (.0150, .0312), (.0150, .084), (-.0150, .084), (-.023, .0728)]          # the dark inside: floor, far wall, and both ends
        i0 = self.add_v([[x, y, z] for z in (z0, z1) for x, y in ring], {"root": 1.0})
        for f in ([0, 1, 6, 5], [1, 2, 7, 6], [0, 4, 3, 2, 1], [5, 6, 7, 8, 9]):
            c = np.array([0, .056, .075])
            q = np.array([self.v[i0 + i] for i in f])
            self.add_f([i0 + i for i in (f if np.cross(q[1] - q[0], q[2] - q[0]) @ (c - q[0]) > 0 else f[::-1])], lin("#171920"))
        return self


def longbow_rifle():
    """The rifle of the sheet: red-brown stock with the mountain mark, pale receiver, long octagonal barrel, sling."""
    S = Rifle()
    st = lambda y0, y1, w, c=.3: octo((y0 + y1) / 2, w, abs(y1 - y0) / 2, c)
    # stock: butt, comb, wrist
    bar(S, -.360, -.340, st(-.135, .035, .021), st(-.133, .037, .022), STEEL_D)
    secs = [(-.340, -.130, .036, .022), (-.235, -.088, .050, .021), (-.165, -.062, .058, .020), (-.120, -.050, .030, .017), (-.050, -.034, .040, .018), (-.005, -.010, .062, .020)]
    for a, b in zip(secs[:-1], secs[1:]):
        bar(S, a[0], b[0], st(*a[1:]), st(*b[1:]), WOOD)
    S.block((0, -.040, -.020), (.030, .075, .038), WOOD, xf.rx(24), .007)
    # receiver, bolt, sights
    bar(S, -.02, .165, octo(.052, .023, .032), octo(.052, .023, .032), PALE)
    bar(S, .165, .185, octo(.052, .023, .032), octo(.052, .018, .020), STEEL)
    S.block((0, .088, -.005), (.018, .014, .045), STEEL_D, None, .003)
    m0 = S.mark()
    S.block((0, .088, .085), (.016, .012, .075), STEEL_D, None, .002)
    m1 = S.mark()
    S.pole([(-.022, .060, .01), (-.044, .050, .006), (-.056, .030, .002)], [.006, .005, .009], STEEL_D, 5)
    m2 = S.mark()
    S.block((-.0235, .055, .075), (.004, .030, .075), STEEL)
    m3 = S.mark()
    S.block((.0235, .055, .075), (.004, .030, .075), STEEL)
    # barrel, fore stock, magazine tube, front sight
    bar(S, .185, .74, octo(.058, .0155, .0155), octo(.058, .0135, .0135), STEEL_D)
    bar(S, .165, .40, octo(.034, .019, .019), octo(.036, .015, .014), WOOD)
    bar(S, .40, .55, octo(.036, .009, .009), octo(.036, .008, .008), STEEL)
    S.block((0, .044, .385), (.040, .050, .024), BRASS, None, .005)
    S.block((0, .082, .715), (.008, .026, .018), STEEL_D)
    S.block((0, .069, .715), (.022, .010, .030), STEEL_D)
    S.shell([np.array([[x, y, .7402] for x, y in octo(.058, .008, .008)]), np.array([[x, y, .70] for x, y in octo(.058, .006, .006)])], lin("#1D1F28"), None, False, True, flip=True)
    # trigger, lever
    S.pole([(0, .016, .020), (0, -.026, .024), (0, -.034, .060), (0, .018, .085)], [.0045] * 4, STEEL_D, 4)
    S.pole([(0, .014, .050), (0, -.014, .044)], [.0045, .003], STEEL_D, 4)
    S.pole([(0, -.030, .028), (0, -.060, -.004)], [.005, .005], STEEL, 4)
    # sling hangs in a shallow curve
    pts = [(0, -.080, -.23), (.004, -.135, -.15), (.006, -.170, -.04), (.006, -.165, .10), (.005, -.120, .24), (0, .015, .385)]
    S.pole(pts, [(.013, .003)] * 6, LEA, 4, up=(1, 0, 0))
    # mark on both sides of the butt
    cs = Cast(S)
    for s in (1, -1):
        def put(u, v):
            h = cs.tree.ray_cast((s * .3, v, u), (-s, 0, 0), .4)
            return np.array(h[0]) + [s * .0015, 0, 0]
        uv = [(-.325, -.060), (-.298, -.010), (-.280, -.035), (-.254, .012), (-.234, -.022), (-.214, -.005), (-.198, -.035)]
        for a, b in zip(uv[:-1], uv[1:]):
            a, b = np.array(a), np.array(b)
            d_ = (b - a) / np.linalg.norm(b - a)
            nn = np.array([-d_[1], d_[0]]) * .006
            q = [put(*(a + nn)), put(*(b + nn)), put(*(b - nn)), put(*(a - nn))]
            i0 = S.add_v(q)
            f = [i0, i0 + 1, i0 + 2, i0 + 3]
            nr = np.cross(q[1] - q[0], q[2] - q[0])
            S.add_f(f if nr[0] * s > 0 else f[::-1], FUR_D)
    S.weigh(0, {"root": 1.0})
    for i in range(m0, m3):
        S.w[i] = {"handle" if m1 <= i < m2 else "bolt": 1.0}
    # inside: the rod, four rounds one above the other, and the case of the shot that was fired
    S.pole([(0, .060, -.013), (0, .060, .076)], [.0085, .0085], STEEL, 6, {"handle": 1.0, "#away": 1.0})
    for i in range(4):
        cartridge(S, RF_STACK + [0, (i - 1.5) * .011, 0], {"round" if i == 3 else "rounds": 1.0, "#away": 1.0})
    case = np.array([-.004, .060, .137])
    cartridge(S, case, {"case": 1.0, "#away": 1.0}, True)
    top = RF_STACK + [0, .0165, 0]
    sk = Skel([("root", None), ("bolt", "root"), ("handle", "bolt"), ("rounds", "root"), ("round", "root"), ("case", "root")],
              {"root": (0, 0, 0), "bolt": RF_AXIS, "handle": RF_AXIS, "rounds": RF_STACK, "round": top, "case": case})
    size = lambda k: np.repeat(np.where(k, 1.0, GONE)[:, None], 3, 1)
    clips = {}
    for name, T in (("cycle", RF_T), ("reload", RF_RT)):
        t = np.arange(int(round(T * 30)) + 1) / 30.0
        a, b = rf_bolt(t, name)
        z = lambda v: np.stack([0 * v, 0 * v, v], -1)
        c = dict(t=t, loop=False, rot={"handle": xf.rz(-a)}, pos={"bolt": RF_AXIS - z(b)}, scale={})
        if name == "cycle":
            # the magazine waits until the case is out, then lifts the next round before the bolt, which takes it along into the barrel
            low = -.012 * ramp(t, (1, .10, .20), (-1, RF_EJECT, RF_EJECT + .05))
            fwd = ramp(t, (1, .47, .60), (-1, .70, .76))
            c["pos"]["rounds"] = RF_STACK + np.stack([0 * t, low, 0 * t], -1)
            c["pos"]["round"] = top + np.stack([0 * t, low - .009 * fwd, .050 * fwd], -1)
            u = np.clip(t - RF_EJECT, 0, .30)
            fly = np.stack([-2.0 * u, .006 * xf.sm(.30, .40, t) + 1.35 * u - 4.9 * u ** 2, -.058 * ramp(t, (1, .30, .42)) - .5 * u], -1)
            home = t > .765
            c["pos"]["case"] = case + np.where(home[:, None], 0, fly)
            c["rot"]["case"] = xf.ry(np.where(home, 0, -1150 * u))
            c["scale"]["case"] = size((t < .69) | (t > .79))
        else:
            p, tilt = rf_rounds(t)
            R = xf.rx(tilt)
            for n, r in (("rounds", RF_STACK), ("round", top)):
                c["pos"][n], c["rot"][n], c["scale"][n] = p + xf.mv(R, r - RF_STACK), R, size(t > RF_TAKE - .001)
        clips[name] = c
    return sk, S, clips, [("Muzzle", None, (0, .058, .748))]


SUPPORT = {"launcher": (0, .0, .235), "longbow_rifle": (0, .012, .27)}          # where the left hand holds them
WORKED = {"launcher": launcher, "longbow_rifle": longbow_rifle}
