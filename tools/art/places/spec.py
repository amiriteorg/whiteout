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

for n, lo, hi, size, more in (("watchtower", 2000, 3000, [None, (13.8, 16.0), None], ["BridgeRail", "Bridge", "Fire"]), ("footbridge", 700, 1200, [None, None, (12.0, 14.6)], ["EndA", "EndB"]),
                                ("cable_station", 2400, 3500, None, ["Wheel", "Winch", "CableTop", "Dock", "Fire"]), ("cable_car", 700, 1200, None, ["Floor"]), ("pylon", 500, 800, [None, (9.5, 10.3), None], ["CableL", "CableR"]),
                                ("carriage", 2000, 3000, None, ["Door", "Fire"]), ("locomotive", 2300, 3500, None, ["Fire"]), ("rail_straight", 150, 300, [None, None, (5.98, 6.02)], []), ("signal_box", 1200, 1800, None, ["Door", "Signal", "Fire"])):
    SPEC[n] = ("line", lo, hi, size, more)
for n, lo, hi, size, more in (("drowned_house_a", 800, 1200, None, []), ("drowned_house_b", 800, 1200, None, ["Fire"]), ("drowned_house_c", 800, 1200, None, []), ("drowned_spire", 1000, 1600, [None, (12.5, 14.5), None], ["Bell"]),
                              ("street_lamp", 180, 300, [None, (2.6, 3.2), None], ["Flame"])):
    SPEC[n] = ("drowned", lo, hi, size, more)
for n, lo, hi, size, more in (("chapel", 2400, 3500, [None, (8.5, 10.6), None], ["Door", "Bell", "Fire"]), ("fishing_hut", 800, 1200, None, ["Door", "Fire", "Hole"]), ("stable", 1500, 2200, None, ["Lantern"]), ("dock", 650, 1000, None, ["Lantern"]),
                              ("stone_bridge", 1300, 2000, [None, None, (18.0, 21.0)], []), ("bell_frame", 500, 800, None, ["Bell"]), ("bell", 250, 400, [None, (1.2, 1.6), None], ["Clapper"])):
    SPEC[n] = ("rest", lo, hi, size, more)
SPEC["serpents_sanctuary"] = ("sanctuary", 12000, 26000, None, ["Floor", "Shell", "Crystals", "Fall", "Works", "Pool", "DoorLeft", "DoorRight", "Door", "Start", "Stand1", "Stand2", "Stand3", "ShaftTop", "ShaftFoot"])
SPEC["serpent_asleep"] = ("sleeper", 3000, 9000, None, ["Head", "Lids"])
ALONE = ["serpents_sanctuary", "serpent_asleep"]        # a room one is either in or not: nothing of it is ever seen from afar, so it has no far model

SOLID = [n for n, s in SPEC.items() if s[0] != "relics"]        # has a collision mesh
LODS = [n for n in SOLID if SPEC[n][2] > 1500 and n not in ALONE]        # has a far model of about a quarter


def is_relic(n):
    return n in RELICS or n in TOOLS


def path(n):
    return os.path.join(MODELS, "relics" if is_relic(n) else "places", n + ".glb")


def everything():
    return list(SPEC) + [n + "_lod" for n in LODS]
