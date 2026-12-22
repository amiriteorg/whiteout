# Character and wildlife contract

Direction: `docs/04a-art-direction.md` and `docs/concept/characters.png`. Pipeline as in `art-gate-a.md`; external models under the same CC0
rule as `art-world.md` (Quaternius' animated animals are a plausible base for wildlife; restyle them). Owner: character_art.
Code in `tools/art/characters/`, output in `game/assets/models/characters/` and `game/assets/models/wildlife/`, manifest in
`game/assets/MANIFEST-characters.json`.

## People: one bone hierarchy, own proportions
Bones: `root, hips, spine, chest, neck, head, shoulder_l/r, upper_arm_l/r, lower_arm_l/r, hand_l/r, upper_leg_l/r, lower_leg_l/r, foot_l/r,
hand_socket_r, back_socket, scarf_1..4, coat_l_1..2, coat_r_1..2, coat_b_1..2` (coat bones move skirts and capes). Smooth weights at joints, no
gaps. Face +Z. 3k to 6k triangles, one material, vertex colour.
- Playable: `scout`, `tracker`, `courier`, `ranger` exactly in the spirit of the sheet. Back view matters most.
- Suspects: `mira` (relay keeper, long pale-grey coat, headset, severe braid), `ivar` (guide, big beard, wolf-fur collar, rope),
  `runa` (healer, short smock, plum shawl, satchel), `soren` (quartermaster, round, apron coat, ledger, spectacles), `aksel` (the dead
  leader, grey-blue coat; used only in the `dead` pose).
- Hostile: `sentinel` (still, dark cloak, hood hiding the face, ember sash), `warden` (taller, antler-like hood frame, carries an ice lance).

Animations (in place, exact names; loops marked *):
`idle*`, `idle_look*`, `walk*` (2.8 m/s), `run*` (4.7), `sprint*` (6.5), `walk_back*`, `strafe_l*`, `strafe_r*` (2.6), `turn_l`, `turn_r`,
`jump`, `double_jump` (tuck or twist, 0.45 s), `fall*`, `land`, `land_hard`, `roll`, `slide*`, `dash` (0.35 s), `glide*` (arms spread, body
pitched forward), `flap` (0.5 s), `aim_idle*`, `fire`, `reload` (1.1 s), `interact`, `talk*`, `talk_b*`, `sit*`, `hit`, `downed*`, `revive*`, `victory`, `dead*`,
`windup` (0.8 s), `strike` (0.35 s), `throw` (0.9 s, release at 0.6).
Quality bar: weight, anticipation, overlap in scarf, coat and hair, clear poses, feet planted at the stated speeds. This is
the feature the owner cares about most.
- `wings.glb`: folding wings that attach to `back_socket`: feather-like faceted planes in porcelain and ember, bones `wing_l_1..3`,
  `wing_r_1..3`, clips `fold`, `unfold` (0.3 s), `glide*`, `flap` (0.5 s).
- `launcher.glb` (short-range burst) and `longbow_rifle.glb` (slow precise, like the sheet), grip at origin, muzzle +Z, node `Muzzle`.

## Wildlife: 500 to 2k triangles, one material, vertex colour
`reindeer`, `fox` (arctic, pale), `hare`, `wolf`, `raven`, `eagle`. Clips: ground animals `idle*`, `graze*` (or `sniff*`), `look`, `walk*`, `run*`, `jump`;
wolf adds `howl`, `growl*`, `bite`; birds `idle*`, `hop`, `takeoff`, `fly*`, `soar*`. State the ground speed each walk and run was made for in the
manifest (`speeds`), so code can match it.
