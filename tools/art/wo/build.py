"""Carpentry kit: walls with openings, boards, snow roofs, porches, windows, furniture, box colliders."""
import math
import random
import numpy as np
from . import palette as P
from .mesh import Mesh, rot, euler, ring, convex, add_box_colliders, add_hulls
from .glb import Glb

UP = np.array([0, 1.0, 0])
SILVER = P.lin("#BDB1B0")          # old paint and old wood after thirty winters


class B:
    def __init__(self, seed=1):
        self.m = Mesh()
        self.col = []
        self.hulls = []
        self.rnd = random.Random(seed)
        self.inner = set()
        self.lamps = []
        self.panes = []          # where a window lets the cold in: a spot on the floor before it
        self.shut = []          # planes nothing can be seen behind: (outward normal, offset); see cull()
        self.room = None          # a second B: what furnishes the room, drawn only from nearby
        self.inner_glow = .92          # how much of the lamplight is baked in
        self.lit = False          # real lamps hang in this room in the game (lamps.gd), so the pigments keep their own colour

    # ---- raw --------------------------------------------------------
    def quad(self, a, b, c, d, col, em=0.0):
        i = self.m.add_v([a, b, c, d])
        self.m.add_f([i, i + 1, i + 2, i + 3], col, 0, em)

    def collide(self, c, s, M=None):
        self.col.append((np.asarray(c, float), np.asarray(s, float), M))

    def hull(self, points):
        """A solid with these corners, for what is not a box."""
        self.hulls.append(convex(points))

    def box(self, c, s, col, M=None, solid=False, **k):
        self.m.box(c, s, col, M, **k)
        if solid:
            self.collide(c, s, M)

    def beam(self, a, b, w, h, col, solid=False, snow=False):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        L = np.linalg.norm(d)
        z = d / L
        x = np.cross(UP, z)
        x = np.array([1.0, 0, 0]) if np.linalg.norm(x) < 1e-3 else x / np.linalg.norm(x)
        y = np.cross(z, x)
        M = np.stack([x, y, z], 1)
        self.m.box((a + b) / 2, (w, h, L), col, M)
        if snow:
            self.m.box((a + b) / 2 + y * (h / 2 + .035), (w * 1.15, .07, L * .985), P.SNOW, M, (.7, .99))
        if solid:
            self.collide((a + b) / 2, (w, h, L), M)

    def inside(self, fn):
        """Everything fn() adds counts as interior: warm light is baked onto it."""
        n = len(self.m.f)
        fn()
        self.inner.update(range(n, len(self.m.f)))

    # ---- walls ------------------------------------------------------
    def boards(self, o, ux, uy, W, H, bw, cols, top=None, age=None):
        """Boards along uy filling a W x H rect. top(s) gives the height at s for gables.
        age: (foot, height) of an outer wall. Snow and splashing water have silvered its boards from the foot up, some more than others; under the eaves the paint is still deep."""
        n = max(1, round(W / bw))
        o, ux, uy = np.asarray(o, float), np.asarray(ux, float), np.asarray(uy, float)
        for i in range(n):
            s0, s1 = W * i / n, W * (i + 1) / n
            h0, h1 = (H, H) if top is None else (top(s0), top(s1))
            if max(h0, h1) < .02:
                continue
            c = P.mix(cols[self.rnd.randrange(len(cols))], cols[self.rnd.randrange(len(cols))], .5)
            pts = [o + ux * s0, o + ux * s1, o + ux * s1 + uy * h1, o + ux * s0 + uy * h0]
            if top is not None:
                mid = (s0 + s1) / 2
                if top(mid) > (h0 + h1) / 2 + .01:
                    pts.insert(3, o + ux * mid + uy * top(mid))
            i0 = self.m.add_v(pts)
            lo = P.mix(c, P.SHADOW * .7, .22)
            cs = [lo, lo] + [c] * (len(pts) - 2)
            if age:
                w = random.Random(int(abs(pts[0][0]) * 991 + abs(pts[0][2]) * 577 + i))
                bare = w.uniform(.34, .74) + (.22 if w.random() < .2 else 0)
                for k, q in enumerate(pts):
                    u = float(np.clip((q[1] - age[0]) / age[1], 0, 1))
                    cs[k] = P.mix(P.mix(cs[k], SILVER, bare * (1 - u) + .12 * bare), P.mix(c, P.WOOD_DARK, .5), .30 * max(0, u - .55) / .45)
            self.m.add_f([i0 + k for k in range(len(pts))], cs, 0)

    def courses(self, o, ux, uy, W, H, bw, cols):
        """Running-bond stone blocks filling a rect."""
        o, ux, uy = np.asarray(o, float), np.asarray(ux, float), np.asarray(uy, float)
        n = max(1, round(H / (bw * .62)))
        for r in range(n):
            y0, y1 = H * r / n, H * (r + 1) / n
            s = -bw * (.5 if (r + int(round(o[1] * 3))) % 2 else 0)
            while s < W - .01:
                e = min(s + bw * self.rnd.uniform(.85, 1.15), W)
                if W - e < bw * .3:
                    e = W
                a = max(s, 0)
                if e - a > .02:
                    c = P.mix(cols[self.rnd.randrange(len(cols))], cols[self.rnd.randrange(len(cols))], .5) * self.rnd.uniform(.93, 1.04)
                    self.quad(o + ux * a + uy * y0, o + ux * e + uy * y0, o + ux * e + uy * y1, o + ux * a + uy * y1, c)
                s = e

    def wall(self, a, b, y, h, t, openings=(), ext=(P.PLANK,), inn=(P.WOOD_PALE,), bw=.42, stone=False, solid=True, gable=None, inner=True, loft=()):
        a, b = np.array([a[0], y, a[1]], float), np.array([b[0], y, b[1]], float)
        L = np.linalg.norm(b - a)
        u = (b - a) / L
        n = np.cross(u, UP)
        rects, s = [], 0.0
        for o in sorted(openings):
            rects.append((s, o[0], 0, h))
            if o[2] > 0:
                rects.append((o[0], o[1], 0, o[2]))
            if o[3] < h:
                rects.append((o[0], o[1], o[3], h))
            s = o[1]
        rects.append((s, L, 0, h))
        for s0, s1, y0, y1 in rects:
            if s1 - s0 < .01 or y1 - y0 < .01:
                continue
            (self.courses if stone else self.boards)(a + u * s0 + UP * y0 + n * t / 2, u, UP, s1 - s0, y1 - y0, bw, ext, **({} if stone else {"age": (y, h)}))
            if inner:          # in three bands, so that lamplight can fall off along the boards
                m = max(1, round((y1 - y0) / 1.2))
                for i in range(m):
                    self.rnd2 = random.Random(int(s0 * 97 + abs(a[0]) * 31 + abs(a[2]) * 17))
                    self.inside(lambda: self.panel(a + u * s1 + UP * (y0 + (y1 - y0) * i / m) - n * t / 2, -u, s1 - s0, (y1 - y0) / m, bw * 1.4, inn))
            if solid:
                M = np.stack([u, UP, n], 1)
                self.collide(a + u * (s0 + s1) / 2 + UP * (y0 + y1) / 2, (s1 - s0, y1 - y0, t), M)
        c = P.mix(ext[0], P.WOOD_DARK, .5)
        for s0, s1, y0, y1 in openings:
            p = lambda s, yy, k: a + u * s + UP * yy + n * t / 2 * k
            self.quad(p(s0, y1, -1), p(s0, y1, 1), p(s0, y0, 1), p(s0, y0, -1), c)
            self.quad(p(s1, y1, 1), p(s1, y1, -1), p(s1, y0, -1), p(s1, y0, 1), c)
            self.quad(p(s0, y1, -1), p(s1, y1, -1), p(s1, y1, 1), p(s0, y1, 1), c)
            if y0 > .01:
                self.quad(p(s0, y0, 1), p(s1, y0, 1), p(s1, y0, -1), p(s0, y0, -1), c)
        if gable:
            f = lambda s: gable * (1 - abs(2 * s / L - 1))
            o = a + UP * h + n * t / 2
            self.boards(o, u, UP, L, gable, bw, ext, f)
            if solid:
                self.hull([q + UP * h + n * k for q in (a, b, a + u * L / 2 + UP * gable) for k in (-t / 2, t / 2)])
            self.quad(b + UP * h - n * t / 2, a + UP * h - n * t / 2, a + u * L / 2 + UP * (h + gable) - n * t / 2, a + u * L / 2 + UP * (h + gable) - n * t / 2, inn[0])
        return a, u, n, L

    def window(self, w, s0, s1, y0, y1, t, frame=P.WOOD_PALE, lit=1.0, mx=1, my=1, deep=0.0, lattice=0):
        a, u, n, L = w
        o = lambda s, y, k: a + u * s + UP * y + n * k
        g0, g1 = P.GLOW, P.GLOW_HOT
        dk = P.lin("#48536F")
        c0, c1 = P.mix(dk, g0, lit), P.mix(dk, g1, lit)
        k = t / 2 - .05 if deep == 0 else deep
        e = lit
        self.quad(o(s0, y0, k), o(s1, y0, k), o(s1, y1, k), o(s0, y1, k), [c0, c0, c1, c1], e)
        if deep == 0:
            # from the room: frosted panes with the cold evening behind them
            c = o((s0 + s1) / 2, y0, -t / 2 - .02)
            z = -t / 2 - .028          # a casing on the wall of the room, with a board to put things on
            for q0, q1, r0, r1 in ((s0 - .09, s0, y0, y1), (s1, s1 + .09, y0, y1)):
                self.quad(o(q1, r0, z), o(q0, r0, z), o(q0, r1, z), o(q1, r1, z), P.WOOD)
            M = np.stack([u, UP, n], 1)
            self.m.box(o((s0 + s1) / 2, y1 + .05, z), (s1 - s0 + .30, .12, .05), P.WOOD, M)
            self.m.box(o((s0 + s1) / 2, y0 - .03, z - .04), (s1 - s0 + .30, .05, .15), P.WOOD_PALE, M)
            self.panes.append((c - n * .85 - UP * (c[1] - w[0][1]), 1.15))
            d0, d1 = P.lin("#D9BFD6"), P.lin("#A9A6DC")
            self.quad(o(s1, y0, k - .02), o(s0, y0, k - .02), o(s0, y1, k - .02), o(s1, y1, k - .02), [d0, d0, d1, d1], 1.0)
        M = np.stack([u, UP, n], 1)
        f = .09
        q = t / 2 + .02
        for s in (s0, s1):
            self.m.box(o(s, (y0 + y1) / 2, q), (f, y1 - y0 + f, .07), frame, M)
        self.m.box(o((s0 + s1) / 2, y1 + .02, q), (s1 - s0 + .24, .11, .10), frame, M)
        self.m.box(o((s0 + s1) / 2, y0 - .02, q + .03), (s1 - s0 + .24, .08, .16), frame, M)
        self.m.box(o((s0 + s1) / 2, y0 + .05, q + .035), (s1 - s0 + .14, .08, .13), P.SNOW, M, (.9, .5))
        if lattice:          # leaded panes: slanting bars both ways, cut off at the frame
            wd, ht = s1 - s0, y1 - y0
            p = wd / lattice
            for d in (-1, 1):
                for i in range(-int(ht / p) - 1, lattice + int(ht / p) + 2):
                    c0_ = s0 + p * (i + .5)          # where the bar meets the sill
                    t0, t1 = sorted(((s0 - c0_) * d, (s1 - c0_) * d))
                    t0, t1 = max(t0, 0), min(t1, ht)
                    if t1 - t0 > .12:
                        g = .026          # half the bar's width, measured along the sill
                        z = k + .02 + .006 * d
                        self.quad(o(c0_ + d * t0 - g, y0 + t0, z), o(c0_ + d * t0 + g, y0 + t0, z), o(c0_ + d * t1 + g, y0 + t1, z), o(c0_ + d * t1 - g, y0 + t1, z), frame)
            mx = my = 0
        for i in range(mx):
            s = s0 + (s1 - s0) * (i + 1) / (mx + 1)
            self.m.box(o(s, (y0 + y1) / 2, k + .025), (.045, y1 - y0, .04), frame, M)
            if deep == 0:
                self.m.box(o(s, (y0 + y1) / 2, k - .04), (.045, y1 - y0, .03), P.WOOD, M)
        for i in range(my):
            y = y0 + (y1 - y0) * (i + 1) / (my + 1)
            self.m.box(o((s0 + s1) / 2, y, k + .025), (s1 - s0, .045, .04), frame, M)
            if deep == 0:
                self.m.box(o((s0 + s1) / 2, y, k - .04), (s1 - s0, .045, .03), P.WOOD, M)

    def panel(self, o, ux, W, H, bw, cols):
        """The boards of a room: a dark one behind, and the joints between the others show it."""
        n = max(1, round(W / bw))
        o = np.asarray(o, float)
        self.quad(o - np.cross(ux, UP) * .012, o + ux * W - np.cross(ux, UP) * .012, o + ux * W + UP * H - np.cross(ux, UP) * .012, o + UP * H - np.cross(ux, UP) * .012, P.mix(cols[0], P.WOOD_DARK, .72))
        for i in range(n):
            s0, s1 = W * i / n + (.009 if i else 0), W * (i + 1) / n - (.009 if i < n - 1 else 0)
            c = P.mix(cols[self.rnd2.randrange(len(cols))], cols[self.rnd2.randrange(len(cols))], .5) * self.rnd2.uniform(.84, 1.02)
            self.quad(o + ux * s0, o + ux * s1, o + ux * s1 + UP * H, o + ux * s0 + UP * H, c)

    def trim_door(self, w, s0, s1, y1, t, frame=P.WOOD_PALE):
        a, u, n, L = w
        M = np.stack([u, UP, n], 1)
        for s in (s0 - .06, s1 + .06):
            self.m.box(a + u * s + UP * y1 / 2 + n * (t / 2 + .02), (.14, y1, .09), frame, M)
        self.m.box(a + u * (s0 + s1) / 2 + UP * (y1 + .07) + n * (t / 2 + .03), (s1 - s0 + .42, .16, .12), frame, M)

    # ---- roofs ------------------------------------------------------
    def gable_roof(self, c, W, D, rise, over=.45, snow=.30, along="z", solid=True, deck=P.WOOD_DARK, ends=.45, stations=5, icicles=10, drip=1.0):
        """W spans the slope direction, D runs along the ridge. c is the centre at eave height."""
        c = np.asarray(c, float)
        hw = W / 2
        sl = rise / hw
        R = np.eye(3) if along == "z" else rot("y", 90)
        x1 = hw + over
        ye = -over * sl
        L = D + 2 * ends

        def put(x, y, z):
            return R @ np.array([x, y, z]) + c
        # deck
        dk = [(-x1, ye), (0, rise), (x1, ye), (x1, ye + .10), (0, rise + .10), (-x1, ye + .10)]
        prof = [np.array([put(x, y, z) for x, y in dk]) for z in (-L / 2, L / 2)]
        self.m.loft([prof[1], prof[0]], [deck, deck], smooth=False)
        # one thick quilt of snow: it rolls over the eaves, bulges a little between the rafters and is rounded off at the gables
        rs = []
        zs = [-L / 2 - .12, -L / 2 + .10] + [-L / 2 + L * i / (stations - 1) for i in range(1, stations - 1)] + [L / 2 - .10, L / 2 + .12]
        for i, z in enumerate(zs):
            end = i in (0, len(zs) - 1)
            s = snow * (1 + self.rnd.uniform(-.13, .13)) * (.50 if end else 1.0)
            o = 0.0 if end else self.rnd.uniform(.02, .10)
            side = [(x1 + .04, ye + .05), (x1 + .13 + o, ye + s * .16), (x1 + .12 + o, ye + .04 + s * .62), (x1 - .16, ye + .10 + s * .98 + .16 * sl), (hw * .46, rise * .54 + s * 1.08 + .1), (.30, rise - .30 * sl + s * 1.10 + .10)]
            q = [(-x, y) for x, y in side] + [(0, rise + s * 1.02 + .06)] + side[::-1] + [(0, rise + .09)]
            rs.append(np.array([put(x, y, z) for x, y in q]))
        self.m.loft(rs[::-1], [P.SNOW] * len(rs), smooth=True, capcol=P.mix(P.SNOW, P.SNOW_DEEP, .4))
        for k in range(icicles):
            sx = self.rnd.choice((-1, 1))
            z = self.rnd.uniform(-L / 2 + .1, L / 2 - .1)
            h = self.rnd.uniform(.14, .42) * drip
            p = put(sx * (x1 + .02), ye + .08, z)
            i0 = self.m.add_v([p + np.array(q) * [drip ** .6, 1, drip ** .6] for q in ([-.035, 0, -.02], [.035, 0, -.02], [0, 0, .04])] + [p + [0, -h, 0]])
            for f in ((0, 1, 3), (1, 2, 3), (2, 0, 3)):
                self.m.add_f([i0 + q for q in f][::-1], P.lin("#CFE2EE"), 0)
        if solid:
            for sx in (-1, 1):
                a = math.degrees(math.atan2(rise, hw)) * -sx
                M = R @ rot("z", a)
                ln = math.hypot(x1, x1 * sl)
                # from just under the boards to the top of the snow, so that feet stand on what is drawn
                mid = np.array([sx * x1 / 2, (ye + rise) / 2 + (snow * 1.1 - .03) / 2, 0])
                self.collide(R @ mid + c, (ln + .05, (snow * 1.1 + .15) * x1 / ln, L), M)
        return ye

    def shed_roof(self, c, W, D, drop, snow=.24, yaw=0, solid=True, deck=P.WOOD_DARK, icicles=8):
        """Lean-to: high edge at local z=0, low edge at z=D, W wide."""
        c = np.asarray(c, float)
        R = rot("y", yaw)
        put = lambda x, y, z: R @ np.array([x, y, z]) + c
        hw = W / 2
        a = [np.array([put(x, 0, 0), put(x, .1, 0), put(x, .1 - drop, D), put(x, -drop, D)]) for x in (-hw, hw)]
        self.m.loft([a[0], a[1]], [deck, deck], smooth=False)
        rs = []
        xs = [-hw - .12, -hw + .08, 0.0, hw - .08, hw + .12]
        for i, x in enumerate(xs):
            s = snow * (1 + self.rnd.uniform(-.13, .13)) * (.5 if i in (0, 4) else 1.0)
            rs.append(np.array([put(x, .09, -.02), put(x, .10 + s, -.02), put(x, .10 + s * 1.10 - drop * .55, D * .55), put(x, .10 + s * .98 - drop * .92, D * .92),
                                put(x, .06 + s * .62 - drop, D + .13), put(x, .02 + s * .16 - drop, D + .14), put(x, .05 - drop, D + .05)]))
        self.m.loft(rs, [P.SNOW] * 5, smooth=True, capcol=P.mix(P.SNOW, P.SNOW_DEEP, .4))
        for k in range(icicles):
            p = put(self.rnd.uniform(-hw, hw), .06 - drop, D + .03)
            h = self.rnd.uniform(.12, .38)
            i0 = self.m.add_v([p + [-.035, 0, -.02], p + [.035, 0, -.02], p + [0, 0, .04], p + [0, -h, 0]])
            for f in ((0, 1, 3), (1, 2, 3), (2, 0, 3)):
                self.m.add_f([i0 + q for q in f][::-1], P.lin("#CFE2EE"), 0)
        if solid:
            ang = math.degrees(math.atan2(drop, D))
            self.collide(put(0, (snow + .06) / 2 - drop / 2, D / 2), (W, (snow + .10) * D / math.hypot(D, drop), math.hypot(D, drop)), R @ rot("x", ang))

    def banked(self, a, b, h, reach=1.1, k=4, ground=None):
        """Snow the wind has packed against a wall that runs from a to b (plan; the open air on the right of travel), as high as h. ground: how far the slope lies below
        the floor at each of the k + 1 stations, where a house stands on a hillside."""
        a, b = np.array([a[0], 0, a[1]], float), np.array([b[0], 0, b[1]], float)
        u = (b - a) / np.linalg.norm(b - a)
        n = np.cross(u, UP)
        rs = []
        for i in range(k + 1):
            f = i / k
            t = (.10 if i in (0, k) else self.rnd.uniform(.72, 1.08)) * h
            r = reach * (.45 if i in (0, k) else self.rnd.uniform(.85, 1.2))
            o = a + (b - a) * f - UP * (ground[i] if ground else 0)
            rs.append(np.array([o - n * .05 + UP * t, o + n * r * .16 + UP * t * .97, o + n * r * .46 + UP * t * .60, o + n * r * .84 + UP * t * .14, o + n * r * 1.15 - UP * .30, o - n * .05 - UP * .30]))
        self.m.loft(rs if np.cross(rs[0][1] - rs[0][0], rs[0][2] - rs[0][1]) @ (b - a) > 0 else [r[::-1] for r in rs], [P.SNOW] * len(rs), smooth=True, cap0=False, cap1=False)
        for p, q in zip(rs, rs[1:]):
            self.hull(np.concatenate([p, q]))

    def chimney(self, c, w, h, col=P.STONE_COOL):
        c = np.asarray(c, float)
        for i in range(int(h / .42)):
            k = P.mix(col, P.STONE, self.rnd.random() * .6)
            s = w * self.rnd.uniform(.94, 1.05)
            self.m.box(c + [0, .42 * i + .21, 0], (s, .425, s), k)
        y = .42 * int(h / .42)
        self.m.box(c + [0, y + .05, 0], (w * 1.22, .12, w * 1.22), P.STONE_DARK)
        self.m.box(c + [0, y + .16, 0], (w * 1.12, .14, w * 1.12), P.SNOW, None, (.8, .8))
        self.collide(c + [0, h / 2, 0], (w, h, w))

    def porch(self, c, W, D, h, yaw=0, posts=3, col=P.WOOD, rail=(), gap=None, floor_t=.22, drop=.45, hi=.35, steps=True, step_w=2.0, step_n=1):
        """Deck in local +Z from the wall. Posts, knee braces, beam, lean-to roof. gap = open part of the front rail: a half width or (x0, x1).
        step_n treads (rise .20, depth .38) lead down from the gap; ask for enough to reach below the snow."""
        g0, g1 = gap if isinstance(gap, tuple) else (-(gap or 0), gap or 0)
        c = np.asarray(c, float)
        R = rot("y", yaw)
        put = lambda x, y, z: R @ np.array([x, y, z], float) + c
        n = max(3, int(W / .42))
        for i in range(n):
            x = -W / 2 + W * (i + .5) / n
            self.m.box(put(x, -floor_t / 2, D / 2), (W / n - .025, floor_t, D), P.mix(P.WOOD_PALE, P.WOOD, self.rnd.random()), R)
        self.collide(put(0, -floor_t / 2, D / 2), (W, floor_t, D), R)
        zf = D - .16
        for i in range(posts):
            x = -W / 2 + .14 + (W - .28) * i / (posts - 1)
            self.box(put(x, h / 2, zf), (.19, h, .19), col, R, solid=True)
            self.m.box(put(x, .10, zf), (.27, .20, .27), P.STONE_DARK, R)
            for sx in (-1, 1):
                if -W / 2 < x + sx * .6 < W / 2:
                    self.beam(put(x, h - .62, zf), put(x + sx * .55, h - .06, zf), .10, .10, col)
            self.beam(put(x, h - .02, zf), put(x, h + hi - .02, .02), .12, .14, col)
        self.beam(put(-W / 2 - .1, h + .02, zf), put(W / 2 + .1, h + .02, zf), .17, .20, col)
        self.shed_roof(put(0, h + hi + .06, -.02), W + .5, D + .42, (hi) * (D + .42) / D + .03, yaw=yaw)
        for side in rail:
            segs = {"l": [((-W / 2 + .1, .15), (-W / 2 + .1, zf))], "r": [((W / 2 - .1, .15), (W / 2 - .1, zf))],
                    "f": [((-W / 2 + .1, zf), (g0, zf)), ((g1, zf), (W / 2 - .1, zf))]}[side]
            for (xa, za), (xb, zb) in segs:
                for yy, tk in ((.92, .10), (.50, .07)):
                    self.beam(put(xa, yy, za), put(xb, yy, zb), tk, tk, col, snow=yy > .9)
                a, b = put(xa, .5, za), put(xb, .5, zb)
                self.beam_collider(a, b, .12, 1.0)
        if steps:
            for i in range(step_n):
                y, z, cx = -.20 * (i + 1), D + .19 + .38 * i, (g0 + g1) / 2
                self.m.box(put(cx, y - .07, z), (step_w, .14, .40), P.mix(P.WOOD_PALE, P.WOOD, .3 * (i % 2)), R)
                self.m.box(put(cx, y - .24, z - .04), (step_w - .16, .20, .30), P.WOOD_DARK, R)
                self.m.box(put(cx - step_w * (.36 if i % 2 else -.37), y + .02, z), (step_w * .22, .05, .32), P.SNOW, R, (.8, .7))
                self.collide(put(cx, y - .30, z), (step_w, .60, .38), R)

    def beam_collider(self, a, b, w, h):
        d = b - a
        L = np.linalg.norm(d)
        if L < .05:
            return
        z = d / L
        self.collide((a + b) / 2, (w, h, L), np.stack([np.cross(UP, z), UP, z], 1))

    # ---- furniture --------------------------------------------------
    def table(self, c, s=(1.4, .78, .8), col=P.WOOD, yaw=0):
        R = rot("y", yaw)
        c = np.asarray(c, float)
        w, h, d = s
        self.m.box(c + [0, h - .035, 0], (w, .07, d), P.mix(col, P.WOOD_PALE, .5), R)
        for x in (-1, 1):
            for z in (-1, 1):
                self.m.box(c + R @ np.array([x * (w / 2 - .08), (h - .07) / 2, z * (d / 2 - .08)]), (.09, h - .07, .09), col, R)
        self.collide(c + [0, h / 2, 0], (w, h, d), R)

    def chair(self, c, yaw=0, col=P.WOOD):
        R = rot("y", yaw)
        c = np.asarray(c, float)
        p = lambda x, y, z: c + R @ np.array([x, y, z])
        self.m.box(p(0, .45, 0), (.44, .05, .42), P.WOOD_PALE, R)
        for x in (-.18, .18):
            self.m.box(p(x, .225, .17), (.05, .45, .05), col, R)
            self.m.box(p(x, .50, -.19), (.05, 1.0, .05), col, R)
        for y in (.66, .90):
            self.m.box(p(0, y, -.19), (.40, .11, .035), P.WOOD_PALE, R)
        self.collide(p(0, .3, 0), (.44, .6, .44), R)

    def stove(self, c, yaw=0, pipe=2.0):
        R = rot("y", yaw)
        c = np.asarray(c, float)
        p = lambda x, y, z: c + R @ np.array([x, y, z])
        self.m.box(p(0, .5, 0), (.62, .72, .52), P.CHARCOAL, R, bevel=.06)
        for x in (-.22, .22):
            for z in (-.18, .18):
                self.m.box(p(x, .07, z), (.07, .14, .07), P.CHARCOAL, R)
        self.m.box(p(0, .88, 0), (.70, .05, .60), P.lin("#3A4350"), R)
        self.m.box(p(0, .48, .262), (.34, .24, .02), P.GLOW, R, em=1.0)
        for i in range(2):
            self.m.box(p(0, .43 + .1 * i, .28), (.36, .025, .02), P.CHARCOAL, R)
        self.m.tube([p(0, .9, -.1), p(0, .9 + pipe, -.1)], [.075, .075], P.CHARCOAL, 6)
        self.collide(p(0, .5, 0), (.66, 1.0, .56), R)
        self.lamps.append((p(0, .6, .5), 2.6))

    def hanging_lamp(self, c, drop=.5):
        c = np.asarray(c, float)
        self.m.tube([c, c - [0, drop, 0]], [.012, .012], P.CHARCOAL, 3)
        q = c - [0, drop + .16, 0]
        self.m.loft([ring(q + [0, .10, 0], .17, .17, 6), ring(q + [0, .18, 0], .05, .05, 6)], [P.CHARCOAL] * 2, smooth=False)
        self.m.loft([ring(q - [0, .06, 0], .05, .05, 6), ring(q + [0, .02, 0], .10, .10, 6), ring(q + [0, .10, 0], .07, .07, 6)], [P.GLOW_HOT] * 3, smooth=False, em=1.0)
        self.lamps.append((q, 3.6))

    def shelf(self, c, w=1.4, yaw=0, n=3, h=1.7, goods=True):
        R = rot("y", yaw)
        c = np.asarray(c, float)
        p = lambda x, y, z: c + R @ np.array([x, y, z])
        for x in (-w / 2, w / 2):
            self.m.box(p(x, h / 2, 0), (.05, h, .30), P.WOOD, R)
        for i in range(n):
            y = .30 + (h - .35) * i / (n - 1)
            self.m.box(p(0, y, 0), (w, .04, .30), P.WOOD_PALE, R)
            if goods:
                (self.books_on if goods == "books" else self.goods_on)(lambda x, yy, z, y=y: p(x, y + .02 + yy, z), R, w, h if i < n - 1 else 0)
        self.collide(p(0, h / 2, 0), (w, h, .32), R)

    def goods_on(self, p, R, w, h):
        """Jars, tins and folded cloth, a few of each together and then a gap."""
        r, x = self.rnd, -w / 2 + .12
        while x < w / 2 - .14:
            kind, k = r.choice(("jar", "tin", "cloth", "box")), r.choice((P.EMBER_DARK, P.TEAL, P.OCHRE_DARK, P.IVORY_DARK, P.STEEL, P.LEATHER))
            for _ in range(r.choice((1, 2, 3))):
                if x > w / 2 - .14:
                    break
                z = r.uniform(-.03, .05)
                if kind in ("jar", "tin"):
                    a, hh = (.052, r.uniform(.15, .20)) if kind == "jar" else (.062, .13)
                    q = lambda rad, yy: ring(p(x, yy, z), rad, rad, 6)
                    if kind == "jar":
                        self.m.loft([q(a, 0), q(a, hh * .72), q(a * .72, hh)], [k, k, P.mix(k, P.IVORY, .3)], smooth=False, cap0=False, capcol=P.BRASS)
                    else:
                        self.m.loft([q(a, 0), q(a, hh)], [k, k], smooth=False, cap0=False, capcol=P.STEEL_LIGHT)
                    x += .135
                elif kind == "cloth":
                    for j in range(2):
                        self.m.box(p(x + .06, .03 + .06 * j, 0), (.24 - .02 * j, .055, .22), P.mix(k, P.IVORY, .25 + .3 * j), R)
                    x += .30
                    break
                else:
                    hh = r.uniform(.11, .17)
                    self.m.box(p(x + .03, hh / 2, 0), (.19, hh, .22), P.mix(k, P.WOOD_PALE, .5), R @ rot("y", r.uniform(-5, 5)))
                    x += .24
                    break
            x += r.uniform(.05, .20)

    def books_on(self, p, R, w, h):
        """Backs of books, tall and thin, the last of a row leaning on the others."""
        r, x = self.rnd, -w / 2 + .07
        while x < w / 2 - .12:
            row = []
            for j in range(r.choice((3, 4, 5))):
                if x > w / 2 - .10:
                    break
                row.append((x, r.uniform(.05, .085), r.uniform(.21, .29), r.choice((P.EMBER_DARK, P.TEAL, P.OCHRE_DARK, P.NAVY_LIGHT, P.LEATHER, P.IVORY_DARK))))
                x += row[-1][1] + .006
            for j, (x_, s, hh, k) in enumerate(row):
                q = [[-s / 2, 0, .10], [s / 2, 0, .10], [s / 2, hh, .10], [-s / 2, hh, .10], [-s / 2, 0, -.09], [s / 2, 0, -.09], [s / 2, hh, -.09], [-s / 2, hh, -.09]]
                i0 = self.m.add_v([p(x_ + s / 2 + a, b, c) for a, b, c in q])
                # only what shows: no top above the eye, no side against a taller neighbour
                left, right = j == 0 or row[j - 1][2] < hh - .01, j == len(row) - 1 or row[j + 1][2] < hh - .01
                for f, seen in (((0, 1, 2, 3), True), ((3, 2, 6, 7), p(0, 0, 0)[1] < 1.9), ((1, 5, 6, 2), right), ((4, 0, 3, 7), left)):
                    if seen:
                        self.m.add_f([i0 + v for v in f], k, 0)
            if x < w / 2 - .2:          # one that fell over against its neighbours
                k, a = r.choice((P.EMBER_DARK, P.TEAL, P.OCHRE_DARK)), math.radians(24)
                self.m.box(p(x + .07, .125, 0), (.05, .25, .18), k, R @ rot("z", math.degrees(a)))
            x += r.uniform(.20, .42)

    def bunk(self, c, yaw=0, blanket=P.EMBER):
        R = rot("y", yaw)
        c = np.asarray(c, float)
        p = lambda x, y, z: c + R @ np.array([x, y, z])
        self.m.box(p(0, .28, 0), (.95, .22, 2.0), P.WOOD, R)
        self.m.box(p(0, .45, .0), (.86, .16, 1.9), P.IVORY, R, bevel=.05)
        self.m.box(p(0, .50, .32), (.92, .16, 1.24), blanket, R, bevel=.05)
        self.m.box(p(0, .57, -.76), (.6, .14, .34), P.PORCELAIN, R, bevel=.05)
        self.m.box(p(0, .5, -1.0), (.95, .9, .07), P.WOOD, R)
        self.collide(p(0, .35, 0), (.95, .7, 2.05), R)

    # ---- output -----------------------------------------------------
    def save(self, path, name, gen, dist=1.0, strength=.55, ground=0.0, rays=32, lamp_gain=1.0, floor=.0, nodes=None):
        m = self.m
        self.cull(m, self.inner)
        self.bury(m, self.inner)
        if self.room is not None:
            self.cull(self.room.m)
            self.bury(self.room.m)
            self.room.panes = self.panes
        self.lamplight(m, self.inner, lamp_gain, self.inner_glow, self.lit)
        g = Glb(gen)
        mat = g.material("vertex_paint")
        p, n, c, t, _ = m.bake(dist=dist, strength=strength, ground=ground, rays=rays, floor=floor)
        g.node(name, mesh=g.mesh(name, p, n, c, t, mat))
        total = len(t)
        if self.room is not None:
            r = self.room
            self.lamplight(r.m, range(len(r.m.f)), lamp_gain, .42, True)          # below a half: the game hangs a light on whatever glows more
            p, n, c, t, _ = r.m.bake(dist=.5, strength=.5, ground=None, rays=rays, occ=m)
            g.node(name + "Room", mesh=g.mesh(name + "Room", p, n, c, t, mat))
            self.col += r.col
            total += len(t)
        add_box_colliders(g, name + "Walls_", self.col)
        add_hulls(g, name + "Hull_", self.hulls)
        for k, v in (nodes or {}).items():
            g.node(k, translation=[float(x) for x in v])
        g.save(path)
        return total

    def cull(self, m, inner=None):
        """Leaves out the undersides of what stands on a floor and the backs of what hangs on a wall."""
        keep, now = [], set()
        for i, f in enumerate(m.f):
            if self.shut and (inner is None or i in inner):
                p = np.array([m.v[k] for k in f[0]])
                n = np.cross(p[1] - p[0], p[2] - p[0])
                n /= np.linalg.norm(n) + 1e-12
                if any(n @ q > .985 and (p @ q).min() > d - .035 and (p @ q).max() < d + .09 for q, d in self.shut):
                    continue
            if inner is not None and i in inner:
                now.add(len(keep))
            keep.append(f)
        m.f = keep
        if inner is not None:
            self.inner = now

    def bury(self, m, inner=None):
        """Leaves out the faces that lie wholly inside another solid of the same mesh: the top of a table's leg, the end of a shelf in its side."""
        up = list(range(len(m.v)))

        def root(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i
        for f in m.f:
            for k in f[0][1:]:
                up[root(k)] = root(f[0][0])
        parts = {}
        for i, f in enumerate(m.f):
            parts.setdefault(root(f[0][0]), []).append(i)
        solids = []
        for k, fs in parts.items():
            if not 4 <= len(fs) <= 40:
                continue
            edges = [(a, b) for i in fs for a, b in zip(m.f[i][0], list(m.f[i][0][1:]) + [m.f[i][0][0]])]
            if len(set(edges)) != len(edges) or any((b, a) not in set(edges) for a, b in edges):
                continue          # not closed
            v = np.array([m.v[j] for j in sorted({j for i in fs for j in m.f[i][0]})])
            planes = []
            for i in fs:
                p = np.array([m.v[j] for j in m.f[i][0]])
                n = sum(np.cross(p[j] - p[0], p[j + 1] - p[0]) for j in range(1, len(p) - 1))
                if np.linalg.norm(n) > 1e-9:
                    n = n / np.linalg.norm(n)
                    planes.append((n, n @ p.mean(0)))
            N, d = np.array([n for n, _ in planes]), np.array([d for _, d in planes])
            if (v @ N.T <= d + .003).all():
                solids.append((k, N, d, v.min(0) - .004, v.max(0) + .004))
        keep, now = [], set()
        for i, f in enumerate(m.f):
            p, k = np.array([m.v[j] for j in f[0]]), root(f[0][0])
            n = sum(np.cross(p[j] - p[0], p[j + 1] - p[0]) for j in range(1, len(p) - 1))
            n = n / (np.linalg.norm(n) + 1e-12)
            lo, hi = p.min(0), p.max(0)
            for q, N, d, a, b in solids:
                if q != k and (lo >= a).all() and (hi <= b).all():
                    e = p @ N.T - d
                    if (e <= .002).all() and not ((e.min(0) > -.004) & (N @ n > -.9)).any():
                        break
            else:
                if inner is not None and i in inner:
                    now.add(len(keep))
                keep.append(f)
        m.f = keep
        if inner is not None:
            self.inner = now

    def lamplight(self, m, faces, lamp_gain, most, lit):
        warm, cold = P.lin("#FFBF7C"), np.array([.60, .74, 1.12])
        for i in faces:
            idx, cs, es, sg = m.f[i]
            nc, ne = [], []
            for k, c, e in zip(idx, cs, es):
                if e > .5:
                    nc.append(c)
                    ne.append(e)
                    continue
                g = 0.0
                for q, r in self.lamps:
                    d = np.linalg.norm(m.v[k] - q) / r
                    g += math.exp(-d * d * (1.9 if lit else 1.4))
                g = min(g, 1.0) * lamp_gain
                if lit:          # a pool of warmth under each lamp, and the corners and what lies under a window left to the cold
                    k = min(1, sum(math.exp(-2.2 * (np.linalg.norm(m.v[k] - q) / r) ** 2) for q, r in self.panes))
                    g = g * (1 - .45 * k)
                    far = np.clip(1 - g * 1.25, 0, 1) * .62 + .38 * k
                    nc.append(np.minimum(P.mix(c * (1 + .34 * g), c * cold * .84, far), 1))
                    ne.append(max(most * (.10 + .90 * g), e))
                    continue
                g = .30 + .70 * g
                nc.append(np.minimum(P.mix(c, P.mix(c, warm, .16) * warm * 1.55, g), 1))
                ne.append(max(most * g, e))
            m.f[i] = (idx, nc, ne, sg)
