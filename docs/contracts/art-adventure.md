# Adventure art contract

Plan: `docs/09-adventure-plan.md` (sections 3a, 4, 5, 6). Direction: `04a`, `04b`. Everything in `art-characters.md` still holds: bones, one
material, linear vertex colour, +Z forward, planted feet, project-owned original work, a manifest entry for every file. Existing files, bones
and clip names must keep working.

## P. People and weapons — `tools/art/characters/`, except `sentinel`, `warden` and the animals
New bone on every person: `hand_socket_l` (left palm, axes mirrored from `hand_socket_r`).

**Weapons** in `game/assets/models/characters/`, grip at the origin, business end +Z, up +Y:
- `short_bow` (held in the left hand; bones `limb_u`, `limb_l`, `string`; clip `draw`, 0.65 s, linear, so code can scrub it), `arrow` (0.75 m, tip at +Z, origin at the nock)
- `crossbow` (node `Muzzle`; bones for the bow arms and string; clip `reload`, 1.8 s), `bolt` (0.4 m)
- `frost_staff` (1.7 m, crystal head, node `Muzzle` at the crystal), `axe` (one-handed), `shield` (round, 0.75 m, worn on the left forearm, attaches to `hand_socket_l`),
  `bell_mace` (Edda's; a bell on a haft)
- `chest` (old iron-bound cache, node `Lid` hinged so code can open it), `d20` (0.1 m, numerals cut into the faces and readable from 1 m; state in the manifest which rotation shows which number)

**Clips for all playable people** (loops marked *). Clips named "upper" are laid over running legs, so they must start and end in the plain standing pose from the hips down:
- upper: `bow_draw` 0.65, `bow_aim*`, `bow_loose` 0.35, `crossbow_aim*`, `crossbow_fire` 0.4, `crossbow_reload` 1.8, `staff_aim*`, `staff_bolt` 0.35, `staff_charge*`, `staff_orb` 0.5,
  `axe_ready*`, `axe_a` 0.45, `axe_b` 0.45, `axe_c` 0.7, `shield_up*`, `shield_hit` 0.3, `shield_parry` 0.35
- whole body: `slam` 0.7 (Thunderhead: jump and strike the ground at 0.4), `call` 0.9 (hand to mouth), `plant` 0.6 (setting something down), `mantle` 0.5 (hands on a ledge 1.6 m up, ends
  standing on it; root in place, code moves it), `stagger` 0.6, `open` 1.0 (forcing a lid)
- flight: `glide_l*`, `glide_r*` (banked, body leaning into the turn), `glide_dive*`, `glide_flare*`, blended with the present `glide`

**New people**: `edda` (bell-ringer: broad, forty, grey-violet coat with a wide collar, small bells on her belt, plaited iron-grey hair) and `tor` (trapper: lean, moss-green
anorak, snare wire and a coil on his hip, snow goggles pushed up, stubble), playable, with every playable clip. `orm` (the Wayfarer: build him from
`docs/concept/wayfarer.jpg`, all four views, long ears, coat pattern, satchel, charms, braid) with the suspects' clips and `lean*` (on the staff), `point` 1.2, `lift_lamp` 1.4,
`sit_fire*`, `laugh` 1.5; and `lamp_staff.glb` (his birch staff: a ring at the top with the amber stone hanging in it on its own bone so it can swing, node `Flame` at the stone).
`edda` follows the figure in `docs/concept/blood-trail.jpg` and `wings.jpg` instead of the description above: long ears, white braid, layered grey cloak, rust scarf in springy
chains, bedroll, and her small bells. `lantern.glb`: hand lantern as on `relics.jpg`, handle at the origin, on a bone so it swings, node `Flame`; every playable person gets the upper
clip `lantern*` (left arm holding it out).

**Wings** (after `edda` and `tor`), from `docs/concept/wings.jpg`: `wings_crystal`, `wings_owl`, `wings_raven`, `wings_moth`, `wings_aurora`, and the present glider redone as the birch-and-cloth set,
all on the glider's bones and clip names, 900–1,800 triangles each, folded on the back when closed.

Order: weapons and upper clips, then the flight and whole-body clips, then `orm`, then `edda` and `tor`. Commit after each.

## E. Enemies — `tools/art/enemies/` (new), output `game/assets/models/enemies/`, manifest `MANIFEST-enemies.json`
You may import from `tools/art/characters/chars` but not change it, other than `sentinel` and `warden` in `chars/others.py`, which are yours to improve. The people artist works in
the other files there at the same time.

- **`sentinel`, `warden`**: keep the design, files and existing clips. Add, for both: `stalk*` (6.4 m/s for the sentinel, low, long silent strides, arms still, cloak streaming; 2.2 for the warden, a heavy
  tread), `chase*` (5.2 / 2.6), `search*` (standing, the head turning slowly further than it should), `listen*`, `wake` 0.9 (frost cracking off as it straightens), `stagger` 0.6, `knockdown` 0.8,
  `get_up` 1.1, `sidestep_l`, `sidestep_r` 0.45. Sentinel: `lunge` 1.1 (crouch to 0.6, leap 0.6–0.85, land), `cut_a` 0.75 (strike at 0.45), `cut_b` 0.6 (strike at 0.3). Warden: `fan` 1.3 (three
  lances from one sweep at 0.9), `ground_slam` 1.4 (strike at 0.95), `horn` 1.6. Their movement should look wrong in a way you can't name: too smooth, too quiet, stopping dead.
- **`drifter`** (2.5k triangles, 2.4 m): a torn cloak held up by wind around almost nothing, a bone-pale half mask, long sleeves that trail. Clips: `hover*`, `drift*` 6 m/s, `circle_l*`,
  `circle_r*`, `dive` 1.0, `grab` 0.5, `stagger` 0.6, `scatter` 0.9 (comes apart), `gather` 1.2 (comes together). Springy chains named `<name>_1..n` for cloth.
- **`first`** (6k triangles, 5.2 m): the First Listener. A figure that has stood so long it is part of the ice: a cloak grown into the ground, a crown of antler and icicle, one ear turned to the
  floor, both hands on a standing stone. Its silhouette is the giant in `docs/concept/blood-trail.jpg` and `fog-and-night.jpg`: wide branching antlers, long arms, white eyes, dissolving
  into nothing below. It must read from 200 m in fog. Under every mask in this section, long ears. Clips: `listen*`, `turn` 1.5, `stand_up` 4.0 (the ice breaks), `walk*` 1.4, `sweep` 1.8 (strike at 1.1), `ring` 2.0 (strike at 1.3), `call` 2.4,
  `cast` 1.4, `stagger` 1.0, `kneel` 2.5, `still*`, `shatter` 2.0.
- **`shards_still`, `shards_warden`, `shards_first`**: 8–12 separate chunk meshes as child nodes, 20–60 triangles each, each with its origin at its own centre, together roughly
  filling the body, dark cloth outside, pale ice inside with dried
  red (`#48151E`) frozen into the core. The game lets them tumble.

Order: sentinel and warden clips, shards, drifter, first. Commit after each.

## R. Places and relics — `tools/art/places/` (new), output `game/assets/models/places/` and `game/assets/models/relics/`, manifest `MANIFEST-places.json`
Direction: `docs/concept/settlements-ruins.jpg`, `relics.jpg`, `water-ice.jpg`, `docs/04c-dark-side.md` (locked colours), and the buildings already in `game/assets/models/`, which these stand next to. You may
import from `tools/art/*.py` but not change those files; the valley artist is working in `tools/art/wo/` at the same time.

Rules for every building: metres, origin on the ground at the middle of the plan, front +Z, one material, linear vertex colour, `COLOR.a` = 1 − emission (windows and fires glow; the game puts a real light in
front of whatever glows warm), snow lying on every upward face, icicles under eaves, wear and small signs of whoever lived there. A closed collision mesh as a child with the `-colonly` suffix, simple enough to walk
round and into: steps at most 0.35 m, doorways at least 1.1 × 2.1 m, no gaps a 0.32 m capsule sticks in. Interiors where noted: enterable, floor at ground level or up steps.

**Places** (triangles): `watchtower` 3k (14 m, ladder or stair a player can climb, open platform, brazier) with `footbridge` 1.2k (12 m of rope and planks, sags, walkable, ends meet at its two origins ±6 m) ·
`cable_station` 3.5k (interior, winch, big wheel) with `cable_car` 1.2k (origin where it hangs from the cable) and `pylon` 0.8k · `carriage` 3k (snowed-in railway carriage, interior, one door open) and
`locomotive` 3.5k (buried to the footplate) and `rail_straight` 0.3k (6 m, sleepers and drifts) · `chapel` 3.5k (interior: bell frame, pews, one coloured window) · `fishing_hut` 1.2k (on runners, hole in the
floor) · `stable` 2.2k (interior) · `dock` 1k · `stone_bridge` 2k (14 m span, walkable) · `bell_frame` 0.8k with `bell` 0.4k (swings on its own origin) · `signal_box` 1.8k (interior, up a stair).
**Drowned Street**: `drowned_house_a`, `_b`, `_c` 1.2k each (roofs and upper floors standing out of the ice, one with a dormer you can enter), `drowned_spire` 1.6k (church tower up to the bell openings), `street_lamp` 0.3k.
**The Hall**, under the lake: pieces that meet on a 6 m grid: `hall_floor`, `hall_wall`, `hall_wall_niche` (a Still One fits in it), `hall_arch`, `hall_pillar`, `hall_corner`, `hall_stair` (rises 3 m over 6 m), `hall_vault`, 150–500
each, and `bell_stone` 0.8k (3 m, the runes of `glyph` style in the wilds artist's seal door). Dark stone, glacial ice growing over it, cut channels that can glow.
**Relics** 300–900 each, about life size, read at a glance on the ground and as an icon: `owl_feather`, `ember_heart`, `rime_ring`, `wolf_tooth`, `moth_lantern`, `railway_spike`, `stone_eye`, `listeners_bell`; and the tools on the sheet:
`bone_key`, `disc_lock` (three rings as separate nodes that turn), `rune_tablet`, `music_box` (node `Crank`), `puzzle_box`, `telescope` (node `Tube`), `signal_flare`, `flask`, `compass` (node `Needle`), `field_journal`.
For each relic and tool also a 256 px icon with transparency, rendered from the model, in `game/assets/textures/icons/<name>.png`: three-quarter view, soft key light, no text.
**LODs** for everything above 1.5k: `<name>_lod`, about a quarter, no interior.

Order: relics and tools with icons, then the Hall, then the Long Line places (watchtower, footbridge, cable station, carriage, locomotive, rails, signal box, pylon), then the Drowned Street, then the rest. Commit after each.

## Proof for all
The kit's checks extended to the new files (budgets, names, loops, strike times, foot slide under 3 %, both sockets), `--headless --import` without errors, and contact sheets as JPEG under 400 kB in
`docs/captures/adventure/`.
