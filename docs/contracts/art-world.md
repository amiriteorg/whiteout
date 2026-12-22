# World art contract (supersedes the map and world files in art-gate-a.md)

Direction: `docs/04a-art-direction.md` and `docs/concept/`. Pipeline, collider suffixes, axes and renderer limits stay as in
`art-gate-a.md`. Owner: world_art.

## External models
Allowed when they raise quality: CC0 only (e.g. Quaternius, Kenney, Poly Haven), source URL, author and licence recorded in the
manifest, reshaped and recoloured until they look like they belong to the same handcrafted world. Nothing with unclear terms.

## Vastness (owner's word) and "sinister and beautiful"
The player should feel tiny in an enormous, silent landscape. Three depth layers: (1) the playable valley; (2) an outer landscape
to about 1.5 km with no colliders: the frozen fjord continuing north between headlands, forested hill bands, snowfields, a far lit window or
beacon or two; (3) layered massifs to the horizon, each paler and bluer. No visible edge of the world from 60 m up in any
direction. Leave big empty snowfields and open ice: emptiness is the composition. Sinister means small wrong details inside beauty: a single
line of tracks that stops on the ice, one empty chair facing the lake, a lit window in an abandoned house.

## Map: 400 x 400 m, x and z in [-200, 200], north is -Z
Players can fly (about 16 m/s, up to 70 m above ground), so roofs, cliff tops and the far side of things are visible.
| Key | Centre (x, z) | Height | What it is |
|---|---|---|---|
| `refuge` | (0, 128) | 14 | Timber lodge, fire, evidence board wall under a porch, spawn. First view: lake, massif, relay. |
| `lake` | (18, 0), ~150 x 105 m | 0 | Glacier-teal ice, pale cracks. Mesh name starts with `Ice`. |
| `cabin` | (94, -10) | 1.8 | Red lake cabin with porch, enterable. The murder scene is on the shore beside it. |
| `hamlet` | (130, 82) | 2.5 | Three small cabins (one enterable: storage office), pier, boat, lit windows. |
| `woods` | (-112, 64) | 5 to 14 | Birch and spruce forest, winding path, torn scarf on a branch. |
| `bridge` | (-134, -32) to (-100, -84) | 22 | Railway trestle over a ravine, walkable, leading to the ruined stone arch with ember banners. |
| `relay` | (-54, -140) | 38 | Relay station: concrete-and-timber building (enterable), dish, tall mast. |
| `archive` | (72, -144) | 44 | Small round stone observatory (enterable) on a ridge. |
| `pass` | (162, -158) | 30 | Gate between cliffs: extraction. |
Walkable loop: refuge, woods, bridge, relay, archive, pass, cabin, hamlet, refuge, plus shortcuts over the ice. Routes
<= 38 degrees, >= 3 m wide. Cliffs and drifts ring the edge.

## Budgets
Terrain 64k triangles in 16 to 25 tiles (`Terrain_*-col`), ice 3k, outer landscape 14k, backdrop 6k, each building <= 5k, big props <= 1.5k,
trees <= 450 near (plus `_lod` at <= 90 for each tree), rocks <= 200, grass tuft <= 24. Visible scene stays <= 200k triangles and
<= 120 draw calls, shadows included, at phone settings. Vegetation is dense where it matters: about 1600 trees in real stands, 3000 tufts
and shrubs, all multimeshed.

## Files
`terrain.glb`, `ice.glb`, `outer.glb`, `backdrop.glb`, `lodge.glb`, `cabin.glb`, `hamlet_house_a/b.glb`, `storage_office.glb`, `pier.glb`, `boat.glb`,
`trestle.glb`, `arch.glb`, `relay_station.glb`, `relay_mast.glb`, `observatory.glb`, `pass_gate.glb`; scatter kit `spruce_a/b/c`, `birch_a/b/c`
(each with `_lod`), `rock_a/b/c`, `snowbank_a/b`, `shrub_a`, `berry_a`, `grass_tuft`, `fence`, `rail_fence`, `crate`, `barrel`, `woodpile`, `lantern`, `banner`,
`scarf_branch`; clue props `journal`, `ledger`, `radio`, `tape`, `satchel`, `map_note`, `crystal_prism`.
Layout: `game/public_content/world_metadata/valley_layout.json`, version 2, same shape as before, plus:
```json
{"spawns": [4], "landmarks": {"<key above>": [x,y,z]},
 "spots": {"body": [x,y,z,yaw], "board": [...], "clue_cabin": [...], "clue_woods": [...], "clue_relay_a": [...], "clue_relay_b": [...],
           "clue_archive_a": [...], "clue_archive_b": [...], "clue_storage": [...], "clue_refuge": [...], "clue_ridge": [...], "clue_pass": [...],
           "npc_mira": [...], "npc_ivar": [...], "npc_runa": [...], "npc_soren": [...],
           "console_a": [...], "console_b": [...], "lift": [...], "extract": [...]},
 "enemies": [[x,y,z,yaw], ... 14 spread over bridge, relay, archive, pass, woods],
 "updrafts": [[x,y,z,radius,height], ... 9 beside cliffs, ravine and lake shore],
 "wildlife": {"reindeer": [[x,y,z,radius], ...], "fox": [...], "hare": [...], "raven": [...], "wolf": [...]}}
```
Spots sit on a floor or the ground with 1 m of free standing room, never inside a collider. Clue spots inside buildings are at
table height with standing room beside them.

`game/assets/materials/`: `painterly.gdshader` (vertex colour, soft two-tone light ramp, optional wind sway for vegetation),
`ice.gdshader`, `sky.gdshader`, `winter_environment.tres`.
