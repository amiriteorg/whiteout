"""Merges the build reports in the given folder into game/assets/MANIFEST-characters.json."""
import glob
import hashlib
import json
import os
import sys
import struct
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PATH = os.path.join(ROOT, "game", "assets", "MANIFEST-characters.json")
old = json.load(open(PATH)) if os.path.exists(PATH) else {"files": {}}
files = old["files"]
for f in glob.glob(os.path.join(sys.argv[1], ".*.json")):
    info = json.load(open(f))
    name = os.path.basename(f)[1:-5]
    p = os.path.join(ROOT, "game", "assets", "models", info["file"])
    e = dict(id=name, kind=info["kind"], file="models/" + info["file"], generator="tools/art/characters/build.py", creator="WHITEOUT character_art (procedural, no external sources)", licence="project-owned original work",
             sha256=hashlib.sha256(open(p, "rb").read()).hexdigest(), bytes=os.path.getsize(p), triangles=info["triangles"], vertices=info["vertices"], materials=info["materials"], bones=info["bones"])
    adopted = os.path.join(HERE, "adopted", name + ".provenance.json")
    if os.path.exists(adopted):
        e["creator"] = "WHITEOUT character_art, on a base mesh generated with Tripo Studio"
        e["licence"] = "generated for the project on the owner's Tripo Pro account; see provenance"
        e["provenance"] = os.path.relpath(adopted, ROOT)
    for k in ("clips", "speeds", "support_hand", "ankle", "nodes"):
        if k in info:
            e[k] = info[k]
    if os.path.exists(os.path.join(HERE, "adopted", name, "face.json")):       # faces.py came after the build and may have opened the mouth
        with open(p, "rb") as h:
            g = json.loads(h.read(struct.unpack("<12xI4x", h.read(20))[0]))
        q = g["meshes"][0]["primitives"][0]
        e["triangles"], e["vertices"] = g["accessors"][q["indices"]]["count"] // 3, g["accessors"][q["attributes"]["POSITION"]]["count"]
        e["shapes"] = g["meshes"][0].get("extras", {}).get("targetNames", [])
    files[name] = e
external = sorted(e["provenance"] for e in files.values() if "provenance" in e)
json.dump({"version": 1, "external_sources": external, "notes": {
    "shapes": "blend shapes of the mesh Body, 0 to 1: blink (both lids shut) and talk (the jaw down; the mouth open, with orm and ivar only the jaw and beard)",
    "loop": "clips with loop=true must be set to loop by the game; GLB has no loop flag",
    "phase": "in every human gait the left foot lands at 0.0 and the right foot at 0.5 of the clip",
    "speed": "m/s the clip was made for; play at speed/speed to keep feet planted",
    "ride": "in ride and ride_fast the hips bone stays at (0, 0.80, 0): put the model 0.80 m under the mount's seat bone; the trousers reach 0.18 to 0.23 m below the hips bone, so the seat bone wants to be about 0.12 to 0.16 m above the back",
    "wings": "six sets with the same bones and clips: wings (birch and cloth), wings_crystal, wings_owl, wings_raven, wings_moth, wings_aurora. The last frame of fold is the shut set, worn on the back: hold it to show the wings while walking, instead of hiding them. The grips on bone grip meet the fists and are drawn in when shut",
    "hang": "a set of wings goes on back_socket; in hang, glide and flap the fists are 0.27 m to each side, 0.60 up and 0.34 forward of it, chest axes",
    "sockets": "hand_socket_r and hand_socket_l: Y runs along a haft through the closed fist and out at the thumb, Z the way the fingers point; X comes out of the right palm and out of the back of the left hand. Weapons attach with an identity transform",
    "hands": "short_bow, shield and lantern go on hand_socket_l, everything else on hand_socket_r; arrow and bolt go on the bone `string` of their weapon",
    "upper": "bow_*, crossbow_*, staff_*, axe_*, shield_* and lantern start and end in the plain stance from the hips down; lay them over the legs with spine, chest, neck, head, both arms, hand_socket_l/r and finger_l/r_1/2",
    "guns": "rifle_cycle, rifle_reload and launcher_reload start and end in the first frame of aim_idle and run in step with the weapon's own clips: rifle_cycle with longbow_rifle/cycle (from the shot on, in place of fire: its first 0.18 s are the kick), rifle_reload with longbow_rifle/reload, launcher_reload with launcher/reload; launcher/fire goes with fire. In the two rifle clips hand_socket_r leaves the hand and stays with the rifle, so its position is animated as well: lay the clips over the legs with that track, and hang nothing else on the socket meanwhile. Weapon and body are at scale 1",
    "hands": "What each of the five and Edda and Tor do with empty hands: cast, interact and call use the left one, open, since a weapon stays in the right; plant lays both palms on the snow from place to 0.1 s after it, to either side of what is put down; revive holds a friend who plays downed: patient is where that friend's root is from the helper's (metres to the left and ahead) and how far it is turned to the left (degrees), and the spots on shoulder and chest the hands lie on; short people take the upper arm. It is measured for a friend of the helper's own size",
    "gather": "staff_gather goes evenly from the first frame of staff_aim to the first frame of staff_charge: stand it at the share of the charge that is gathered, then play staff_charge as long as it is held",
    "string": "short_bow/draw runs in step with bow_draw and is linear: scrub both to the same second. It stays at 0.65 s during bow_aim and goes to 0 when bow_loose starts. crossbow/reload runs in step with crossbow_reload; its last frame is the spanned bow, its first the loosed one",
    "events": "seconds into the clip: when the string lets go, the staff looses or the blow lands; slam leave = off the ground, call voice = the shout, plant place = the thing stands, mantle hands_off, open give / let_go / up = the lid moves / leaves the hands / stands",
    "mantle": "made for a ledge 1.6 m above the root with its edge 0.36 m ahead. While it plays the game lifts the root by root.up [metres, from, to] and pushes it forward by root.forward, both as smoothstep(from, to, t); it ends standing 0.20 m in from the edge. A higher or lower ledge: move the start of the root, not the clip",
    "open": "stand with the middle of the chest lid.chest_ahead metres in front, its lock towards the person; Lid turns by -degrees * (gives[0] * smoothstep(gives[1], gives[2], t) + flies[0] * smoothstep(flies[1], flies[2], t))",
    "flight": "glide_l, glide_r, glide_dive and glide_flare blend with glide; they bank and pitch the chest and so the wings on back_socket by themselves: about 25 degrees of bank, 47 nose down, 14 nose up. Do not add the same turn to the model",
    "staff": "lamp_staff goes on orm's hand_socket_r in every clip and is never put away: its tip stands on the snow in idle, idle_look, talk, talk_b, interact, sit, sit_fire, lean, point, laugh, downed and revive, and is set down with the left foot in walk. Bone stone: turn it to let the amber swing; Flame is where the light sits and follows it",
    "lantern": "lantern.glb hangs along -X, because the back of the left hand is up in the clip `lantern`; turn it 90 degrees about Z to stand it upright in the world. All of it hangs on the bone swing, which turns about the bail: play its clip swing in step with lantern, or drive the bone so that its -X stays plumb while the bearer runs. Flame is the place for the light and follows the bone",
    "lid": "chest: turn the node Lid by up to -100 degrees about X to open it. How it is shut: show one of the nodes Ice, Lock, Runes and Hum and hide the others; they lie on the shut lid, so hide the last one too when it opens",
    "colour": "COLOR_0 is linear, alpha = 1 - emission; Godot Compatibility needs linear-to-sRGB in the shader"}, "files": files}, open(PATH, "w"), indent=1, sort_keys=True)
print("manifest: %d files, %.1f MB" % (len(files), sum(e["bytes"] for e in files.values()) / 1e6))
