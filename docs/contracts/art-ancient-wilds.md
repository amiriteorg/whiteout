# Art contract: the ancient wilds

Direction: `docs/04b-ancient-wilds.md`, `docs/04a-art-direction.md`, the sheets in `docs/concept/`. Pipeline, axes, colour (COLOR_0 linear, AO in it),
budgets per frame and the skeleton of people stay as in `art-gate-a.md`, `art-world.md` and `art-characters.md`. Everything original; external models only
under the CC0 rule in `art-world.md`. In COLOR_0, alpha = 1 - emission for creatures and props: use it for the cyan veins, eyes, ribbons and runes.
Characters face +Z. GLBs, one material slot. Names are exact. `*` loops.

## A. Creatures: owner creature_art
Code `tools/art/creatures/`, output `game/assets/models/creatures/`, manifest `game/assets/MANIFEST-creatures.json` (with `speeds`, `height`).
| File | Size and budget | Clips |
|---|---|---|
| `elk` | 2.6 m at the shoulder, antlers wide and iced; 5k | `idle*`, `look`, `graze*`, `walk*` 2.0 m/s, `run*` 14 m/s, `jump`, `land`, `bow` (kneels to be mounted), `rear` |
| `owl` | 2.2 m standing, 9 m wingspan, saddle straps; 5k | `perch*`, `look`, `ruffle`, `takeoff`, `fly*` (beats), `soar*`, `dive*`, `land` |
| `manta` | 14 m span, long trailing ribbons; 3k | `glide*` (6 s, wave through wings and ribbons), `turn` |
| `ribbon_fox` | 0.7 m, two ribbon tails that never hang still; 2.5k | `idle*`, `look`, `beckon`, `walk*` 1.5, `run*` 8.5, `jump`, `vanish` |
| `lynx` | 1.1 m at the shoulder, aurora ear tufts; 3k | `idle*`, `look`, `crouch*`, `prowl*` 1.8, `run*` 11, `leap` |
| `wisp` | 0.6 m petals round a light; 600 | `drift*`, `open`, `fade` |
| `branchwalker` | 17 m tall, antlered tree-being, moss, snow and small lit hollows; 6k | `stand*`, `walk*` 1.6, `look`, `bend` |
| `guardian` | 4.5 m of ruin stones with cyan seams; 5k | `rubble*`, `rise` (3 s), `stand*`, `walk*` 1.8, `block`, `slam`, `settle` |
| `serpent` | 46 m long, faceted ice, 16+ spine bones; 5k | `swim*`, `breach` (7 s, one arc out and back, root stays) |
| `spirit_wolf` | 1.3 m at the shoulder, half dissolving into snow; 2.5k | `idle*`, `howl`, `walk*` 1.8, `run*` 9.5, `growl*`, `fade` |
| `moth` | 0.16 m, lit wings; 60, no skeleton, one mesh (it is multimeshed; wing distance from the body in COLOR_0 blue is not needed) | none |
| `musk_ox` | 1.4 m; 2.5k | `idle*`, `graze*`, `walk*` 1.2, `run*` 6, `look`, `stamp` |
| `ptarmigan` | 0.3 m; 700 | `idle*`, `hop`, `takeoff`, `fly*` |
Also restyle in `tools/art/characters/`: `reindeer` without harness and blanket plus `reindeer_cow` (no antlers), `fox` and `hare` to the wildlife sheet
(the fox must not read as a small wolf). Mounts have a bone `seat` (rider's hips, rider faces the creature's front) that follows the back smoothly.
Feet planted at the stated speeds, weight, follow-through, and a clear head turn in `look`: they notice you.

## B. People: owner people_art
In `tools/art/characters/`, output `game/assets/models/characters/`. Same files, bones and clips as now, so the game needs no changes: `scout` becomes Kira,
`tracker` Eli, `courier` Boden, `ranger` Silva (`expedition-cast`). Restyle `ivar` (Weather Observer), `mira` (Ranger, without the bow), `soren` (Lodge Keeper),
`runa` (Traveler, hood down enough to see the face), `aksel` (Courier). Backpacks and bedrolls must leave `back_socket` usable.
New clips for the playable four: `ride*` (astride, hands forward), `ride_fast*` (low over the neck), `hang*` (both hands up on a glider bar, legs trailing), `cast` (0.6 s,
right hand pushes out, release at 0.25), `cast_hold*` (arm out, body braced), `veil` (0.7 s, both arms sweep round), `mount` (0.6 s).
Replace `wings.glb` with the birch-and-cloth glider of `traversal`: same file name, root at `back_socket`, clips `fold`, `unfold` 0.3 s, `glide*`, `flap` 0.5 s (cloth
fills), bar where the hands are in `hang`.

## C. World: owner world_art
In `tools/art/`, layout version 3 in the same file; keep every existing key and position unless a new thing needs the ground.
- Botany: `spruce_a` asymmetrical, `spruce_b` snow-laden, `spruce_c` alpine fir (all less spiky than now, drooping boughs, heavy snow), new `pine_a` wind-bent,
  `trunk_a` dead standing, `sapling_a`, `rushes_a`, `berry_a` lingonberry, `heather_a`, `branch_a`, `moss_a`, `reeds_a` icy, `willow_a`; `_lod` for trees. Same budgets.
- `falls.glb` frozen waterfalls on two cliffs facing the lake, `ice_arch.glb` a natural snow-topped arch hung with ice; both to be flown under.
- `sanctuary`: ruined colonnade and hall near the stone arch, forecourt 14 m clear for the guardian, one room behind a sealed door. `eyrie`: ruined ring of
  arches on a height near `archive`, with a perch, behind a second seal. Observatory gets the broken ribbed dome of the sheets, still enterable.
- `seal_door.glb`: two nodes `Left`, `Right` (each with its collider as a child, origin on the hinge), runes emissive. `perch.glb`. `bloom.glb`: the crystal wall, 5 m wide,
  2.2 m high, no collider, origin at the ground centre, crystals lean out from it, climbable look; `shard.glb` a single crystal, 40 triangles.
- Layout additions: `"seals": {"sanctuary": [x,y,z,yaw], "eyrie": [...]}`, `"perches": [[x,y,z,yaw], 6 of them, open ground]`, `"memories": {"lake_edge": ..., "woods": ..., "relay": ..., "sanctuary": ...}`
  (each `[[x,y,z], ...]`, a walked line of 12 to 30 m), `"secrets": [[x,y,z], 6]`, `"manta_path"`, `"walker_path"`, `"serpent_path"` (closed polylines; the serpent's under the big lake),
  `"moth_trails": {"<landmark>": [[x,y,z], ...]}` for relay, archive and pass, and in `wildlife`: `musk_ox`, `ptarmigan`, `elk`, `lynx`.
