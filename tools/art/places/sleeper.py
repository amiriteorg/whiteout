"""The glacier serpent, asleep round the door of its sanctuary. Old ice below, white plates above, a comb of spines; the head lies on the shoulder of the gate and can be lifted.
Shares the origin of sanctuary.py: set both down at the same spot."""
import random
from craft import *
from wo.mesh import Mesh
from house import bake

GEN = "tools/art/places/sleeper.py"
WHITE, WARM, SHADE = lin("#EEF0F4"), lin("#E3DAD6"), lin("#BFC8DE")
BELLY, BELLY_L, BELLY_D = lin("#5FA3B4"), lin("#9FE3E2"), lin("#3A7387")
EM_ = lin("#5FE6DA")

# where it lies: centre of the body, its thickness, which way its back is turned
BODY = [((-2.5, 10.75, -18.7), 1.00, (0, 1, .1)), ((-.6, 12.3, -19.6), 1.18, (-.35, 1, .1)), ((2.8, 13.5, -20.5), 1.38, (0, 1, .1)), ((6.6, 13.1, -20.5), 1.55, (.35, 1, .15)), ((10.2, 10.9, -19.6), 1.68, (.8, .8, .3)), ((12.5, 7.6, -17.8), 1.76, (1, .5, .5)),
        ((13.0, 4.7, -14.2), 1.80, (.6, .9, .3)), ((11.5, 3.0, -10.2), 1.78, (-.15, 1, .1)), ((13.2, 2.5, -6.4), 1.72, (-.1, 1, .2)), ((16.6, 2.9, -6.6), 1.62, (.15, 1, .1)), ((18.1, 3.9, -10.4), 1.52, (.3, 1, 0)), ((17.5, 5.6, -15.0), 1.42, (.2, 1, 0)), ((15.4, 7.4, -20.0), 1.30, (.1, 1, 0)), ((13.5, 8.2, -24.5), 1.22, (0, 1, 0))]
TAIL = [((-12.0, 8.9, -25.0), 1.10, (0, 1, .1)), ((-13.0, 8.3, -21.6), 1.05, (0, 1, .2)), ((-12.6, 6.9, -18.2), .96, (-.2, 1, .3)), ((-10.6, 5.6, -16.2), .82, (0, 1, .35)), ((-8.6, 4.3, -14.9), .62, (0, .9, .5)), ((-7.2, 3.1, -14.0), .42, (0, .8, .6)), ((-5.7, 2.75, -13.8), .24, (0, 1, .3)), ((-4.8, 3.2, -14.2), .08, (0, 1, .1))]
JOINT = (-2.9, 10.55, -18.45)
FACING = unit(np.array([-.62, -.20, .76]))


def spline(P, step):
    """Points along a smooth line through P, about `step` apart: position, thickness, back, way."""
    X = np.array([np.r_[q[0], q[1], q[2]] for q in P], float)
    X = np.vstack([2 * X[0] - X[1], X, 2 * X[-1] - X[-2]])
    out = []
    for i in range(1, len(X) - 2):
        a, b, c, d = X[i - 1:i + 3]
        k = max(2, int(round(np.linalg.norm(c[:3] - b[:3]) / step)))
        for t in np.arange(k) / k:
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(X[-2])
    out = np.array(out)
    w = [unit(out[min(i + 1, len(out) - 1), :3] - out[max(i - 1, 0), :3]) for i in range(len(out))]
    r = []
    for q, f in zip(out, w):
        u = unit(q[4:7] - f * (q[4:7] @ f))
        r.append((q[:3], float(q[3]), u, f, np.cross(u, f)))
    return r


def plate(m, a, d, n, l, w, col, em=0.0, lift=.20, back=False):
    """One scale: a pointed leaf with a ridge, its root under the one before it."""
    s = unit(np.cross(n, d))
    k = a + d * l * .42 + n * lift * .62
    q = [a - s * w * .32, a + d * l * .40 - s * w * .5 + n * lift * .30, a + d * l + n * lift, a + d * l * .40 + s * w * .5 + n * lift * .30, a + s * w * .32]
    for i in range(4):
        c = col * (1.0, .93, .86, .96)[i]
        m.face([q[i], q[i + 1], k], [c * .82 if i in (0,) else c, c * 1.04, c * 1.06], em, n=n)
    m.face([q[4], q[0], k], col * .8, em, n=n)
    if back:
        m.face([q[1], q[2], q[3]], mix(col, SHADE, .6) * .7, em, n=-n)


def coil(p, P, step=1.12):
    m = p.m
    R = m.r
    S = spline(P, step)
    n = 9
    ang = np.array([-180, -140, -100, -62, -24, 24, 62, 100, 140]) * PI / 180        # from the back round; 0 = back
    ring_ = [[c + (u * math.cos(a) * (.94 if abs(a) < 1.6 else .86) + s * math.sin(a)) * r for a in ang] for c, r, u, f, s in S]
    for i in range(len(S) - 1):
        r = S[i][1]
        for j in range(n):
            k = (j + 1) % n
            a = (ang[j] + (ang[k] if k else PI)) / 2
            low = abs(a) > 1.2
            g = R.random()
            if low:
                c = mix(BELLY_D, BELLY, .4 + .6 * R.random())
                e = .10
                if g > .80:
                    c, e = mix(BELLY_L, EM_, R.random()), .50         # the light it keeps in it
                elif g > .55:
                    c, e = mix(BELLY, BELLY_L, .6), .24
            else:
                c, e = mix(WHITE, SHADE, .5 + .3 * R.random()), .04
            q = [ring_[i][j], ring_[i][k], ring_[i + 1][k], ring_[i + 1][j]]
            o = np.mean(q, 0) - (S[i][0] + S[i + 1][0]) / 2
            if (i + j) % 2:
                m.face([q[0], q[1], q[2]], c, e, n=o)
                m.face([q[0], q[2], q[3]], c * R.uniform(.88, 1.12), e, n=o)
            else:
                m.face([q[0], q[1], q[3]], c, e, n=o)
                m.face([q[1], q[2], q[3]], c * R.uniform(.88, 1.12), e, n=o)
    # plates: rows of five and six, each row half over the next, roots towards the head
    for i in range(len(S) - 1):
        c, r, u, f, s = S[i]
        if r < .2:
            continue
        for a in ((-88, -44, 0, 44, 88) if i % 2 else (-66, -22, 22, 66)):
            t = a * PI / 180
            o = u * math.cos(t) + s * math.sin(t)
            k = mix(mix(WHITE, WARM, R.random() * .8), SHADE, .10 + .30 * abs(a) / 90 + R.uniform(0, .14))
            plate(m, c + o * r * .95 - f * step * .25, unit(f + s * math.sin(t) * .10), o, step * 2.05 * min(1, .5 + r * .5), r * .86, k, .04 if abs(a) < 80 else .10, .22 * r)
        if i % 2 == 0 or r > 1.3:       # the comb along its back
            h = r * R.uniform(.50, .80) * (1.25 if i % 2 == 0 else .7)
            a = c + u * r * 1.02
            tip = a + u * h + f * h * 1.15
            b0, b1 = a - f * r * .34, a + f * r * .42
            k = mix(WHITE, BELLY_L, .25)
            for e in (-1, 1):
                m.face([b0, b1, tip], [k * .84, k * .84, mix(k, EM_, .35)], .12, n=s * e + u * .1)
    if len(P) > 10:                     # body: something to bump into, where one can reach it
        for i in range(0, len(S) - 2, 2):
            c, r, u, f, s = S[i]
            c2, r2, u2, f2, s2 = S[min(i + 2, len(S) - 1)]
            if min(c[1], c2[1]) > 7.6 or c[2] < -20.5:
                continue
            p.lump([c_ + (uu * math.cos(t) + ss * math.sin(t)) * rr * .96 for c_, rr, uu, ss in ((c, r, u, s), (c2, r2, u2, s2)) for t in np.arange(8) * PI / 4])
    else:
        for i in range(0, len(S) - 2, 2):
            c, r, u, f, s = S[i]
            c2, r2, u2, f2, s2 = S[min(i + 2, len(S) - 1)]
            if c[2] > -20 and c[1] < 7.5:
                p.lump([c_ + (uu * math.cos(t) + ss * math.sin(t)) * max(rr, .1) for c_, rr, uu, ss in ((c, r, u, s), (c2, r2, u2, s2)) for t in np.arange(6) * PI / 3])


def head(p):
    """Built along +z, chin down on y = 0, then laid on the stone. Length about 4.6 m with the crest behind it as much again."""
    M = np.stack([unit(np.cross(UP, FACING)), UP, FACING], 1)
    M[:, 1] = np.cross(M[:, 2], M[:, 0])
    J = np.array(JOINT)
    m = p.part("Head", J)
    R = m.r
    G_ = 1.28
    put = lambda x, y, z: J + M @ np.array([x, y, z]) * G_
    v = lambda x, y, z: M @ np.array([x, y, z], float)
    # skull: outline sections from the nape to the nose  (z, half width, crown, cheek height, jaw width, chin)
    sec = [(-.7, 1.02, 1.05, .10, .80, -.86), (.35, 1.30, 1.22, .18, .98, -.92), (1.25, 1.22, 1.08, .20, .92, -.86), (2.15, .88, .72, .12, .70, -.74), (3.05, .62, .42, .04, .52, -.62), (3.75, .46, .22, -.06, .38, -.52), (4.12, .24, .02, -.14, .20, -.42)]
    G = []
    for z, w, top, ch, jw, chin in sec:
        G.append([put(0, top, z), put(w * .52, top * .86 + .02, z), put(w, ch, z), put(w * .92, ch - .26, z), put(jw * .8, chin + .12, z), put(0, chin, z), put(-jw * .8, chin + .12, z), put(-w * .92, ch - .26, z), put(-w, ch, z), put(-w * .52, top * .86 + .02, z)])
    for i in range(len(G) - 1):
        mid = put(0, 0, (sec[i][0] + sec[i + 1][0]) / 2)
        for j in range(10):
            k = (j + 1) % 10
            low = j in (3, 4, 5, 6)
            q = [G[i][j], G[i][k], G[i + 1][k], G[i + 1][j]]
            o = np.mean(q, 0) - mid
            c = mix(WHITE, SHADE, R.uniform(.05, .35)) if not low else mix(mix(BELLY, WHITE, .50), BELLY_L, R.random() * .5)
            e = .05 if not low else .10
            f = ((0, 1, 2), (0, 2, 3)) if (i + (j < 5)) % 2 else ((0, 1, 3), (1, 2, 3))
            for t in f:
                m.face([q[x] for x in t], c * R.uniform(.92, 1.06), e, n=o)
    m.face(G[-1], mix(WHITE, SHADE, .3), .05, n=M[:, 2])
    for e, j in ((1, 3), (-1, 7)):      # the line of the mouth, a thin one, turned up at the corner
        q = [G[i][j] * .72 + G[i][j + e] * .28 + v(e, -.1, 0) * .03 for i in range(6, 1, -1)]
        q.append(q[-1] + (q[-1] - q[-2]) * .30 + v(0, .22, 0))
        for i, (a, b) in enumerate(zip(q, q[1:])):
            w0, w1 = [UP * .055 * s for s in ((.6, 1), (1, 1), (1, 1), (1, .8), (.8, .1))[i]]
            m.face([a - w0, b - w1, b + w1, a + w0], BELLY_D * .45, 0, n=v(e, -.1, .1))
    lids = p.part("Lids", J)
    for e in (-1, 1):
        # heavy brow running back into a horn; under it the eye, and the lid that covers it
        b = [put(e * .50, .50, 2.55), put(e * .96, .52, 1.55), put(e * 1.10, .72, .75), put(e * .62, 1.12, .70), put(e * .40, .86, 1.65)]
        m.face([b[0], b[1], b[4]], WHITE, .05, n=v(e * .4, 1, .2))
        m.face([b[1], b[2], b[3], b[4]], WARM, .05, n=v(e * .3, 1, 0))
        m.face([b[0], b[1], put(e * .97, .30, 1.55), put(e * .66, .28, 2.45)], SHADE * .75, .03, n=v(e, 0, .3))
        eye = [put(e * x, y, z) for x, y, z in ((.735, .20, 2.42), (.945, .33, 2.02), (1.085, .34, 1.62), (1.075, .17, 1.68), (.915, .10, 2.08))]
        m.face(eye, [EM_, lin("#D8FFFA"), EM_, EM_ * .8, EM_], .97, n=v(e, .1, .3))
        o = v(e, .1, .3) * .035
        lid = [q + o for q in eye]
        c = (np.mean(lid, 0)) + o * 1.8
        for i in range(5):
            lids.face([lid[i], lid[(i + 1) % 5], c], mix(WHITE, SHADE, .25 + .1 * (i % 2)), .05, n=o)
        lids.face([lid[3] + o, lid[4] + o, lid[0] + o, lid[0] + o - v(0, .05, 0), lid[4] + o - v(0, .06, 0), lid[3] + o - v(0, .05, 0)], BELLY_D * .35, 0, n=o)
        m.face([put(e * .16, .12, 3.98), put(e * .30, .14, 3.80), put(e * .26, .03, 3.98)], BELLY_D * .4, 0, n=v(e * .5, .6, .8))      # nostril
        # crest: long blades swept back from brow, cheek and jaw
        for x, y, z, dx, dy, dz, l, w in ((.62, 1.06, .75, .20, .62, -1, 3.5, .46), (.98, .72, .55, .46, .34, -1, 2.9, .46), (1.22, .28, .35, .62, .06, -1, 2.4, .46), (1.12, -.20, .30, .52, -.20, -1, 1.9, .40), (.86, -.66, .25, .30, -.36, -1, 1.4, .32), (.28, 1.20, .35, .05, .85, -1, 2.6, .36)):
            a, d = put(e * x, y, z), unit(v(e * dx, dy, dz))
            n = unit(v(e * .5, .9, .2) - d * (v(e * .5, .9, .2) @ d))
            s = np.cross(n, d)
            tip = a + d * l * R.uniform(.94, 1.06) + n * l * .10
            k0 = a + d * l * .34 + n * w * .30
            for q, k in (((a - s * w * .5, a + d * l * .30 - s * w * .62, k0), .92), ((a + d * l * .30 - s * w * .62, tip, k0), .98), ((a + d * l * .30 + s * w * .62, tip, k0), 1.04), ((a + s * w * .5, a + d * l * .30 + s * w * .62, k0), 1.0), ((a - s * w * .5, a + s * w * .5, k0), .9)):
                m.face(list(q), [WHITE * k, mix(WHITE, BELLY_L, .3) * k if q[1] is tip else WHITE * k, WHITE * k], .06, n=n)
            m.face([a - s * w * .5, a + d * l * .30 - s * w * .62, tip, a + d * l * .30 + s * w * .62, a + s * w * .5], mix(SHADE, BELLY, .45), .08, n=-n)
        for i in range(3):              # scales along the snout
            plate(m, put(e * (.34 - .05 * i), .62 - .22 * i + .10, 2.0 + .62 * i), v(e * .12, .10, -1), unit(v(e * .4, 1, .3)), .95, .42, mix(WHITE, WARM, .5), .05, .10)
        for z, y, w in ((.9, -.62, .5), (1.6, -.62, .42), (.1, -.62, .55)):
            plate(m, put(e * .86 * (1.02 - .06 * z), y + .32, z + .3), v(e * .20, -.10, -1), v(e, -.1, 0), 1.0, w, mix(WHITE, SHADE, .3), .07, .10)
    for i in range(4):                  # a comb down the middle of the brow
        z = 1.75 - .62 * i
        a = put(0, .92 + .10 * i, z)
        h = .34 + .26 * i
        for e in (-1, 1):
            m.face([a + v(0, 0, .30), a - v(0, 0, .30), a + v(0, h, -.75 * h - .2)], [WHITE * .9, WHITE * .9, mix(WHITE, EM_, .3)], .10, n=v(e, .1, 0))
    k = p.part_solid.setdefault("Head", Mesh())
    s = Shape(1)
    s.hull([put(x, y, z) for x, y, z in ((-1.2, -.8, 0), (1.2, -.8, 0), (-1.2, .9, 0), (1.2, .9, 0), (-.3, -.5, 4.1), (.3, -.5, 4.1), (0, .1, 4.1))], SNOW)
    k.merge(s)


def serpent_asleep(p):
    coil(p, BODY)
    coil(p, TAIL, 1.0)
    head(p)


NOTE = {"serpent_asleep": "same origin as serpents_sanctuary; Head turns at the neck (about head_lift_axis of serpents_sanctuary.layout.json, up to 18 degrees); hide Lids and its eyes are open"}


def build(name, path, lod=False):
    p = Place(sum(map(ord, name)), lod)
    globals()[name](p)
    t = bake(p, path, name, GEN, ground=None, dist=1.6, strength=.55, rays=28, cold=0)
    return t, dict(note=NOTE[name])
