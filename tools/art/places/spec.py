"""What the contract (docs/contracts/art-adventure.md, section R) asks of every file. Standard library only: read by the manifest, the checks and the build."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MODELS = os.path.join(ROOT, "game", "assets", "models")
ICONS = os.path.join(ROOT, "game", "assets", "textures", "icons")
MANIFEST = os.path.join(ROOT, "game", "assets", "MANIFEST-places.json")

RELICS = "owl_feather ember_heart rime_ring wolf_tooth moth_lantern railway_spike stone_eye listeners_bell".split()
TOOLS = "bone_key disc_lock rune_tablet music_box puzzle_box telescope signal_flare flask compass field_journal".split()

# name: (module, fewest triangles, most triangles, size [x, y, z] as (least, most) in metres with None for free, nodes that must be there)
SPEC = {n: ("relics", 300, 900, None, []) for n in RELICS + TOOLS}
SPEC["disc_lock"] = ("relics", 300, 900, None, ["RingOuter", "RingMiddle", "RingInner"])
SPEC["music_box"] = ("relics", 300, 900, None, ["Crank", "Lid"])
SPEC["telescope"] = ("relics", 300, 900, None, ["Tube"])
SPEC["compass"] = ("relics", 300, 900, None, ["Needle", "Lid"])
SPEC["ember_heart"] = ("relics", 300, 900, None, ["Flame"])
SPEC["moth_lantern"] = ("relics", 300, 900, None, ["Flame"])

six, wall = (5.95, 6.1), (6.9, 7.3)
for n, size, more in (("hall_floor", [six, None, six], []), ("hall_wall", [six, wall, None], []), ("hall_wall_niche", [six, wall, None], ["Stand"]), ("hall_arch", [six, wall, None], []), ("hall_pillar", [None, (4.0, 4.2), None], []),
                      ("hall_corner", [None, wall, None], []), ("hall_stair", [six, None, (5.9, 6.6)], []), ("hall_vault", [six, None, six], [])):
    SPEC[n] = ("hall", 150, 500, size, ["Channels"] + more)
SPEC["bell_stone"] = ("hall", 500, 800, [None, (2.9, 3.15), None], ["Channels"])

SOLID = [n for n, s in SPEC.items() if s[0] != "relics"]        # has a collision mesh
LODS = []         # has a far model of about a quarter


def is_relic(n):
    return n in RELICS or n in TOOLS


def path(n):
    return os.path.join(MODELS, "relics" if is_relic(n) else "places", n + ".glb")


def everything():
    return list(SPEC) + [n + "_lod" for n in LODS]
