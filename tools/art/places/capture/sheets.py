"""Contact sheets of the shipped models in the game's own light: docs/captures/adventure/places-*.jpg, each under 400 kB. sheets.py [name ..]"""
import json
import math
import os
import subprocess
import sys
import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import spec  # noqa: E402

OUT = os.path.join(spec.ROOT, "docs/captures/adventure")
PEOPLE = "res://assets/models/characters/"
T = tempfile.mkdtemp(prefix="wo_places_")


def person(pos, yaw=0, who="scout", clip="idle"):
    return dict(model=PEOPLE + who + ".glb", pos=list(pos), yaw=yaw, clip=clip, lamps=False)


def eye(target, dist, yaw, up=1.6, fov=50):
    """From `dist` metres away, `yaw` degrees round from the front (+Z)."""
    a = math.radians(yaw)
    return dict(pos=[target[0] + dist * math.sin(a), up, target[2] + dist * math.cos(a)], target=list(target), fov=fov)


def render(shots):
    p = T + "/shots.json"
    json.dump(dict(shots=shots), open(p, "w"))
    r = subprocess.run([os.path.join(spec.ROOT, "tools/godot.sh"), "--path", os.path.join(spec.ROOT, "game"), "--rendering-method", "gl_compatibility", "--script", os.path.join(HERE, "shot.gd"), "--", p], capture_output=True, text=True)
    bad = [ln for ln in (r.stdout + r.stderr).splitlines() if "SCRIPT ERROR" in ln or "SHADER ERROR" in ln or "Parse Error" in ln or "cannot read" in ln]
    if bad:
        sys.exit("\n".join(bad))


def sheet(name, shots, tile, size, bg="#20242c"):
    for i, s in enumerate(shots):
        s.setdefault("size", size)
        s["out"] = "%s/%s_%d.png" % (T, name, i)
    render(shots)
    big = "%s/%s.png" % (T, name)
    subprocess.run(["magick", "montage"] + [s["out"] for s in shots] + ["-background", bg, "-geometry", "+3+3", "-tile", tile, big], stderr=subprocess.DEVNULL)
    f = os.path.join(OUT, "places-%s.jpg" % name)
    for q in (86, 80, 74, 66, 58, 50):
        subprocess.run(["magick", big, "-resize", "2000x>", "-quality", str(q), f], check=True)
        if os.path.getsize(f) < 400000:
            break
    print("%7d %s" % (os.path.getsize(f), os.path.relpath(f, spec.ROOT)))


def relics():
    n = spec.RELICS + spec.TOOLS
    sh = []
    src = open(os.path.join(spec.HERE, "relics.py")).read()
    ns = {}
    exec(src[src.index("ICONS = {"):src.index("\n\n", src.index("ICONS = {"))], ns)
    for k in n:
        sh.append(dict(size=[440, 440], ground="none", items=[dict(model=spec.path(k))], cam=dict(icon=ns["ICONS"][k])))
    sheet("relics", sh, "6x", [440, 440], "#aeb4c0")
    it = [dict(model=spec.path(k), pos=[(i % 9 - 4) * .62, 0, (i // 9) * .75]) for i, k in enumerate(n)] + [person((1.0, 0, -1.3), 20)]
    sheet("relics-ground", [dict(mood=m, items=it, cam=c) for m in ("clear", "night") for c in (dict(pos=[0, 1.6, 3.6], target=[0, .15, .1], fov=52), dict(pos=[1.5, .8, 2.0], target=[1.2, .12, .3], fov=50))], "2x", [1000, 520])


def P(name, pos=(0, 0, 0), yaw=0, **k):
    return dict(model=spec.path(name), pos=list(pos), yaw=yaw, **k)


def hall():
    """Three cells by three, and each piece on its own."""
    cold = "#8FD8E0"
    it = [P(n, (x, 0, z)) for x in (-6, 0, 6) for z in (-6, 0, 6) for n in ("hall_floor", "hall_vault") if (x, z) != (0, -6)] + [P("hall_stair", (0, 0, -6)), P("hall_floor", (0, 3, -12)), P("bell_stone")]
    it += [P("hall_arch", (0, 3, -9)), P("hall_arch", (0, 0, 9), 180)] + [P("hall_wall", (x, 0, -9)) for x in (-6, 6)] + [P("hall_wall", (x, 0, 9), 180) for x in (-6, 6)]
    it += [P(n, (s * 9, 0, z), s * -90) for s in (-1, 1) for z, n in ((-6, "hall_wall_niche"), (0, "hall_wall"), (6, "hall_wall_niche"))]
    it += [P("hall_pillar", (x, 0, z)) for x in (-3, 3) for z in (-3, 3)] + [P("hall_corner", (x, 0, z)) for x in (-9, 9) for z in (-9, 9)]
    it += [person((-1.7, 0, 2.2), 150), person((-9.4, .34, 6), 90, "sentinel")]
    lt = [[0, 3.6, .5, 13, 1.3, cold], [-6, 2.5, 6, 9, .8, cold], [6, 2.5, -4, 9, .8, cold], [-2.6, 1.2, 2.6, 7, 1.0]]
    cams = [([5.2, 1.9, 7.6], [-1.5, 2.0, -1], 70), ([-1.2, 1.7, 5.6], [0, 1.6, -3], 62), ([-4.2, 1.7, 2.6], [-9, 1.5, 6], 62), ([2, 1.6, 2.2], [-3, 6.2, -3], 75)]
    sh = [dict(mood="night", ground="none", sun=False, items=it, lights=lt, cam=dict(pos=p, target=t, fov=f)) for p, t, f in cams]
    sheet("hall", sh, "2x", [1000, 600])
    sh = [dict(mood="dusk", ground="none", items=[P(n), person((2.2 if n not in ("hall_pillar", "bell_stone", "hall_corner") else 1.6, 0, 1.6), 200)], cam=dict(pos=[4.5 * d, 3.0 if n != "hall_vault" else .6, 8.5 * d], target=[0, h, 0], fov=50))
          for n, h, d in (("hall_floor", .6, .9), ("hall_wall", 3.2, 1.15), ("hall_wall_niche", 3.2, 1.15), ("hall_arch", 3.2, 1.15), ("hall_pillar", 1.9, .8), ("hall_corner", 3.2, 1.15), ("hall_stair", 1.6, 1.0), ("hall_vault", 4.6, 1.1), ("bell_stone", 1.4, .65))]
    sheet("hall-pieces", sh, "3x", [660, 560])


def cam(pos, target, fov=55):
    return dict(pos=list(pos), target=list(target), fov=fov)


def line():
    """Each place as you come to it, by day, at dusk and by night, and what it is like indoors."""
    tower = [P("watchtower", hide=["BridgeRail"]), P("footbridge", (-10.04, 6.133, -3.435), 90), person((2.6, 0, 5.6), 200), person((-7, 5.55, -3.435), 80, "tracker")]
    dock = [P("cable_station"), P("cable_car", (0, 4.5, 4.2)), P("pylon", (-1.9, -4.5, 22)), person((3.9, 0, 4.4), 250)]
    line_ = [P("rail_straight", (0, 0, 6 * i)) for i in range(-1, 7)] + [P("signal_box", (-6.5, 0, 14), 60), person((1.7, .12, 11), 200)]
    train = [P("carriage"), P("locomotive", (0, 0, 10.4)), P("rail_straight", (0, 0, 18)), P("rail_straight", (0, 0, 24)), person((4.6, 0, 4.6), 230)]
    S = [("clear", tower, cam((-9, 1.7, 17), (-3.2, 6.2, -1), 56)), ("night", tower, cam((9, 1.7, 14), (0, 7.4, 0), 56)), ("dusk", tower, cam((-1.9, 10.9, 2.3), (1, 10.1, -1.5), 72)),
         ("clear", dock, cam((11, 1.8, 13), (0, 3.2, 0), 52)), ("night", dock, cam((12, 1.8, 6), (1, 3.0, -.5), 55)), ("night", dock, cam((1.7, 1.95, -.1), (-.9, 1.3, -4.5), 76)),
         ("clear", train, cam((10, 1.8, 17), (0, 1.9, 6), 55)), ("night", train, cam((9.5, 1.8, -5.5), (0, 1.9, 1.5), 58)), ("night", train, cam((.2, 2.4, 3.7), (-.1, 1.7, -3), 72)),
         ("clear", line_, cam((5.5, 1.8, 3), (-3.2, 2.7, 14), 56)), ("night", line_, cam((2.5, 1.8, 24), (-5.6, 3.0, 13), 56)), ("dusk", [P("signal_box")], cam((1.45, 4.25, 1.7), (-.8, 3.3, -1.8), 74))]
    sheet("line", [dict(mood=m, items=i, cam=c) for m, i, c in S], "3x", [860, 560])
    air = [dict(mood=m, ground="none" if n == "footbridge" else "snow", items=i, cam=c) for n, m, i, c in (
        ("footbridge", "clear", [P("footbridge"), person((0, -.62, 2.7), 180)], cam((5.6, 1.0, 9.5), (0, -.2, 0), 50)), ("pylon", "clear", [P("pylon"), P("cable_car", (1.9, 9.14, 3)), person((2, 0, 4), 230)], cam((9, 1.7, 12), (0, 5.2, 0), 52)),
        ("car", "night", [P("cable_car", (0, 4.0, 0)), person((2.6, 0, 1.4), 240)], cam((4.8, 1.7, 3.6), (0, 1.9, 0), 55)), ("rail", "dusk", [P("rail_straight"), P("rail_straight", (0, 0, 6)), person((0, .12, 1), 180)], cam((3.4, 1.7, 8), (0, .3, 1), 55)),
        ("carriage", "dusk", [P("carriage"), person((3.6, .1, 4.2), 240)], cam((-8, 1.8, 8), (0, 1.9, 0), 52)), ("locomotive", "dusk", [P("locomotive"), person((-3.6, 0, 4.4), 120)], cam((-7, 1.8, 9), (0, 2.1, .8), 50)))]
    sheet("line-pieces", air, "3x", [860, 560])


def drowned():
    A, B, C, T_ = "drowned_house_a", "drowned_house_b", "drowned_house_c", "drowned_spire"
    street = [P(A, (-7.0, 0, -3), 62), P(C, (7.2, 0, -6), -58), P(B, (-7.5, 0, -14), 74), P(T_, (2.5, 0, -24), 20), P(A, (8.5, 0, -17), -75), P("street_lamp", (-2.6, 0, 1.0), 30), P("street_lamp", (3.0, 0, -7.5), 200), P("street_lamp", (-2.4, 0, -15), 80), person((.6, 0, 2.2), 175), person((1.9, 0, .8), 200, "ranger")]
    sh = [dict(mood=m, ground="ice", items=street, cam=c) for m, c in (("clear", cam((-.6, 1.7, 9), (.3, 2.6, -8), 58)), ("night", cam((1.8, 1.7, 8), (-.6, 2.7, -8), 58)))]
    sh += [dict(mood="dusk", ground="ice", items=street, cam=cam((13, 2.2, 6), (0, 2.8, -10), 55))]
    sh += [dict(mood="clear", ground="ice", items=[P(A), person((3.8, 0, 5.2), 215)], cam=cam((-6.5, 1.7, 9.5), (-.6, 2.0, 0), 50)),
           dict(mood="dusk", ground="ice", items=[P(B), person((.1, .3, 4.3), 180)], cam=cam((6.2, 1.8, 8.2), (0, 1.9, 0), 52)),
           dict(mood="night", ground="ice", items=[P(B), person((-.75, .52, -.9), 200)], cam=cam((.5, 2.25, 1.8), (-1.6, 1.3, -1.2), 78)),
           dict(mood="clear", ground="ice", items=[P(C), person((-3.4, 0, 5.4), 150)], cam=cam((5.8, 1.7, 9.6), (0, 2.5, 0), 52)),
           dict(mood="dusk", ground="ice", items=[P(T_), person((3.4, 0, 4.6), 215)], cam=cam((-7, 1.7, 14), (0, 5.4, 0), 56)),
           dict(mood="night", ground="ice", items=[P("street_lamp"), person((-1.1, 0, .5), 110)], cam=cam((1.6, 1.6, 3.6), (-.2, 1.4, 0), 50))]
    sheet("drowned", sh, "3x", [860, 560])


def rest():
    B = [P("bell_frame"), P("bell", (0, 2.96, 0))]
    sh = [dict(mood="clear", items=[P("chapel"), person((2.4, 0, 7.2), 205)], cam=cam((10.5, 1.8, 14), (0, 4.6, 0), 50)),
          dict(mood="night", items=[P("chapel"), person((-1.4, 0, 8.0), 170)], cam=cam((-10.5, 1.8, 13.5), (0, 4.6, 0), 50)),
          dict(mood="dusk", items=[P("chapel"), person((0, .16, .6), 180)], cam=cam((.15, 1.85, 4.0), (0, 2.3, -3), 70)),
          dict(mood="clear", ground="ice", items=[P("fishing_hut"), person((-.4, .3, 1.75), 20)], cam=cam((4.9, 1.7, 5.4), (.5, 1.7, 0), 52)),
          dict(mood="night", ground="ice", items=[P("fishing_hut")], cam=cam((-.75, 1.95, 2.1), (.35, 1.1, -.8), 72)),
          dict(mood="dusk", items=[P("stable"), person((.7, 0, 3.2), 190)], cam=cam((5.5, 2.0, 9), (.8, 2.0, 0), 54)),
          dict(mood="night", items=[P("stable"), person((.6, 0, .9), 180)], cam=cam((1.4, 1.75, 4.6), (-.3, 1.7, -1.5), 66)),
          dict(mood="dusk", ground="ice", items=[P("dock"), person((-.2, .62, 2.6), 10)], cam=cam((4.2, 1.7, -7.5), (-.3, 1.5, .4), 52)),
          dict(mood="clear", ground="none", items=[P("stone_bridge"), person((.2, 1.95, 1.0), 200)], cam=cam((15, .4, 9), (0, .2, 0), 50)),
          dict(mood="dusk", ground="none", items=[P("stone_bridge"), person((0, 1.75, 3), 180)], cam=cam((.2, 2.0, 11.5), (0, 2.0, 0), 56)),
          dict(mood="clear", items=B + [person((1.6, 0, 1.4), 220)], cam=cam((3.8, 1.7, 5.4), (0, 2.0, 0), 52)),
          dict(mood="clear", items=[P("bell", (0, 1.4, 0))], cam=cam((1.0, .9, 2.0), (0, .78, 0), 48))]
    sheet("rest", sh, "3x", [860, 560])


def sanctuary():
    C = os.path.join(spec.ROOT, "game/assets/models/places/serpents_sanctuary.layout.json")
    base = [P("serpents_sanctuary"), P("serpent_asleep")]
    lamp = [[-5.1, 3.9, 22.2, 6, .8]]
    two = [person((-5.9, 2.9, 22.6), 180), person((-9.5, .95, 11), 185, "scout")]
    S = [(two, cam((-5.2, 4.75, 26), (1.6, 4, -8), 62), lamp), ([person((.5, 1.5, -11.6), 185)], cam((0, 3.4, -6), (0, 8, -19), 70), []), ([person((-9.9, 1.5, -4.1), 130)], cam((-12.5, 3, 6), (2, 3.2, -12), 64), []),
         ([person((7.1, .6, 5.4), 220)], cam((14.5, 2.8, 8.5), (-6, 4.5, -8), 66), []), ([person((-1, 3.9, -17.6), 10)], cam((0, 5.6, -18.2), (2, 3.5, 14), 74), []), ([person((-13.2, 1.0, 5.4), 280)], cam((5, 1.7, 2), (-16, 7, -7), 62), []),
         ([], cam((3, 1.7, -3), (14, 5, -13), 66), []), ([], cam((-3, 8, -9.5), (-4.5, 10, -18.5), 50), []),
         ("awake", cam((-9.8, 9.4, -10.2), (-4.0, 10.4, -18), 58), [])]
    sh = []
    for who, c, l in S:
        items = base + (who if who != "awake" else [])
        if who == "awake":              # the head lifted at the neck, the lids gone
            items = [P("serpents_sanctuary"), P("serpent_asleep", hide=["Lids"], turn={"Head": [-11, 0, -9]}), person((-3.4, 3.9, -17.0), 200)]
        sh.append(dict(mood="clear", ground="none", far=False, cave=C, items=items, cam=c, lights=l))
    sheet("sanctuary", sh, "3x", [1000, 600])


def whale():
    """The cloud whale over the valley and close to; one stroke of its swim below."""
    W = lambda pos=(0, 60, 0), yaw=0, t=0: dict(model=os.path.join(spec.ROOT, "game/assets/models/creatures/cloud_whale.glb"), pos=list(pos), yaw=yaw, lamps=False, clip="swim", time=t)
    sh = [dict(mood=m, items=[W((12, 62, -120), y, t), person((-1.6, 0, -2), 172, "runa")], cam=cam((0, 1.8, 4), (12, 34, -90), 64)) for m, y, t in (("clear", 70, 0), ("dusk", 80, 3), ("night", 250, 8))]
    sh += [dict(mood="clear", ground="none", far=False, items=[W()], cam=c) for c in (cam((85, 55, 85), (0, 60, 2), 32), cam((22, 63, 62), (4, 61, 28), 45), cam((60, 115, 30), (0, 60, 0), 40), cam((4, 54, 140), (0, 60, 0), 24), cam((30, 18, 60), (2, 60, 8), 60), cam((30, 75, -70), (0, 64, -30), 50))]
    sh += [dict(mood="clear", ground="none", far=False, items=[W(t=t)], cam=cam((150, 62, 0), (0, 60, -2), 34)) for t in (1, 5, 9)]
    sheet("cloud-whale", sh, "3x", [1000, 560])


SHEETS = {"whale": whale, "relics": relics, "hall": hall, "line": line, "drowned": drowned, "rest": rest, "sanctuary": sanctuary}
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or SHEETS:
        SHEETS[w]()
