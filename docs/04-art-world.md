# 04 · Art and world bible

## Direction
Use the supplied references as broad mood inspiration: expansive landscapes, colorful painterly light, environmental storytelling, soft gradients, sparse deliberate detail, stylized geometry, snow as large graphic shapes. Create original characters, architecture and level layout. No tracing or reproduction of named existing game characters, assets, worlds or artwork.

**Mood:** winter, not Christmas. No Santa, candy canes, festive toy village or red/green holiday costume default. Peaceful scenery contrasts with unsettling game events. Snow covered mountains, rocky cliffs, desaturated wood cabins, frozen rivers, windswept forests, fading sun, warm window light. Use carefully composed vistas and negative space rather than prop clutter.

Palette anchors: snow #E9EAF0, sunlit ivory #FFF4DC, sky #A8CBE7, shadows #667FA5, ice #70B6BA, spruce #395A58, warm stone #A78F78, rust scarf #B6503A, charcoal #28333E. Color alone never signals essential gameplay information.

## Character design
Four interchangeable playable adult snowfolk/rangers with pointed ears, subtly stylized compact proportions (roughly 4 head heights), oversized boots, simple gloves, wool coats, distinctive hoods/hair and scarves. Red-rust scout, desaturated cyan guide, warm ochre courier, muted green mechanic. No class lock. Six NPC silhouettes: ring-fur collar, broad winter coat, short smock, long cloak, field medic, hooded sentinel. Reindeer as natural wildlife or travel mount. Each silhouette readable at actual gameplay camera distance.
- Original rig: root, hips, spine, head, upper/lower limbs, hand sockets, accessory/scarf bones. Shared rig where practical; no copied rig assets.
- Animations: idle, walk, run, sprint, strafe, turn, jump, land, slide, aim, fire, reload, interact, carry, downed, revive; footstep events to align audio/footprints. Blend directional motion and upper body aim; avoid foot sliding.
- Approx 2–5k tris per main character LOD0, 1–2k LOD1 initial budget. Simple expressive face shapes, matte vertex colors/atlas, no realistic pores. Small firearm-like fantasy designs, no real-world brand marks.
- Scarf motion uses simple bone jiggle/animation visual only, not networked physics.

## World scale and layout
Initial full world target 350 × 350m playable bowl, mountainous backdrop not traversable. 3–4 players, 6 distinct regions joined by loops. First slice only 90 × 90m: refuge, lake cabin, small wood path, relay entrance. Full world aim 60–90s across usable routes on foot, polish after measurements.
    [North ridge / observatory]----[Mountain pass / extraction]
             |                            |
    [West woods / ruined bridge]--[Frozen lake]--[East fishing hamlet]
             |             |              |
    [Abandoned railway]---[Refuge / camp]--[Ranch / reindeer path]
- Refuge: safe hub, warm interiors, first movement/tutorial, final evidence board.
- Lake: open ice with navigational landmarks, cabin scene, reflect sky subtly.
- Hamlet: sparse Nordic cabins, usable interiors and clues; readable sightlines, no repetitive buildings.
- Woods: snow-laden spruce and bare birch, broken rails, atmospheric shadows, wildlife. Looped paths and clearly walkable obstacles.
- Ridge: stone ruins, relay observatory, controlled climbing and cooperative environmental puzzle.
- Pass: final story encounter and escape vista. Distant ridge forms silhouette in skyline.
Routes double back via shortcut opens, no enormous empty map. Avoid invisible walls where a cliff/snowdrift can signal boundary. Recover from fall or stuck geometries.

## Level kit
Mesh library (initial): 3 spruce variants, 2 bare birch, 4 snow banks, 5 rocks, 2 cliff modules, 3 cabin shells/roofs, wall/door/window modules, walkway, rail segments, lantern/bench/fence/crate, ice patches, reed/grass tufts, bridges, footprints, actual clue props. Repeat with controlled scale/rotation and color variation; collisions explicit. Add purposeful hero landmarks, not indiscriminate scattering.
- Blender source files + exported GLB, apply units (1 unit = 1m), consistent up-axis import, pivots, named meshes and collider proxies, material count low.
- Use broad geometric forms, selective hand-painted vertex color, simplified lighting ramp, baked light/AO where compatible; no noisy photoreal textures.
- Snow material visually distinguishes horizontal snow; rock is simple faceted plane color. Fog by distance with readable horizon silhouettes. Lake ice matte/translucent-looking via simple tint/fresnel; avoid heavy screen-space reflections.
- Main sun directional, warm light vs blue shadows. Render attractive at baseline Compatibility; expensive effects are optional.
- No extreme post-process; subtle atmospheric fog, limited snow particles, snow footprint decals, restrained muzzle effects; stable read at low internal resolution.

## Camera and UX shot list
1. Exploration: camera follows 3–5m behind at character height+offset, full figure visible, horizon and valley dominate.
2. Aim: camera gently moves closer and shoulder-offset; avoid abrupt FOV changes.
3. Interior: collision-aware spring arm, readable rooms, roof fading only where appropriate.
4. Investigation: context camera may softly focus on object without breaking multiplayer movement; restore after closing.
5. Death/revive: restrained pose and clear silhouette, no graphic detail.
6. World map: simple topographic overview reflecting actual routes; discovered landmarks, ping map, no omniscient secret pins.
7. Whiteout: atmosphere and strong navigation silhouettes; readability remains.
Render representative captures from the running game, not generated concept art. Screenshot acceptance: consistent camera, no clutter, no inaccessible place implied; frame metrics recorded.

## Art gates
Asset provenance manifest: original source/creator/license/attribution, asset ID, export hash, polygon/material counts. Store only authorized references. Reused asset packs require explicit source/license approval. Visual director reviews silhouettes, palette and landmark shots before mass production. No placeholder primitive spam in public vertical-slice presentation. Maintain quality on target mobile hardware; no detached marketing concept pretending to be gameplay.
