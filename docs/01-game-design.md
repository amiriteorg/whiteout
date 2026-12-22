# 01 · Game design

## Product brief
**WHITEOUT** (working title): 3–4 adult elf-like rangers in a frozen Nordic frontier. An expedition leader is found murdered. The valley is isolated ahead of a storm. The team must uncover what happened, confront hostile inhabitants and escape before the mountain pass closes. Violence is non-graphic, but death and betrayal have consequences.

**Pillars**
1. Beauty before menace: vistas, silence, wind-driven grass and scarf movement; suspense from contradictions rather than generic horror graphics.
2. Movement is entertainment: responsive run, jump, slide, ice drift, climb designated ledges and sled downhill. No compulsory long walks.
3. Trust the evidence, not the player: private discoveries, testimony, uncertainty and conflicting personal goals.
4. Actual shooter: aim and fire in 3D, enemy encounters, weapon pickups and meaningful hits; not a menu-based quiz.
5. Everything is a shared physical place: players see each other, physics props and common world changes; clues belong to the scene.
6. Everyone participates until the end: co-op default, accessible combat, short opt-in adversarial mode.

## Modes
### A — Expedition (default)
3–4 players, 35–55 minutes targeted full case. The culprit is an authored NPC; no player traitor. All players can explore and defend themselves. Team wins by making a defensible accusation (culprit, motive, decisive evidence) and completing extraction. A wrong accusation branches to a recovery encounter or partial ending, not a cheap restart. Each player receives an optional private personal objective unrelated to the case truth. Friendly fire off. Downed players can be revived by allies, and return via a safe checkpoint if the team cannot reach them.

### B — Broken Trust (after MVP)
3–4 players, round-based 15–25 minutes. Opt-in only. One player receives a hostile secret objective in four-player mode; three-player mode starts with uncertain NPC complicity instead of forcing a potentially unfair 2v1. Roles and objectives are privately delivered. Sabotage is constrained to reversible game mechanisms; clues essential to solving the authored case have protected alternate copies. Friendly fire enabled only when the lobby opts in. Downed/dead players become restricted echoes who can mark environmental anomalies or play a bounded side objective; cannot reveal hidden truth or spy unrestricted on live players. Server resolves win conditions; no permanent elimination waiting.

### Future
Optional skirmish mode, authored cases, cosmetic character customization, seasonal weather. No persistent economy, battle pass, loot boxes, procedural open world or ranked matchmaking in v1.

## Core loop
Spawn at a refuge → view immediate objective → travel with responsive movement → discover interactive landmark → explore, collect facts, confront adversaries → discuss new evidence with family → solve environmental lock → shared consequence opens next route → accuse and escape. Aim for 2–5 minute beats, alternating calm traversal, investigation and combat.

### Session pacing
- 0–4 min: refuge tutorial using movement, interaction, shooting a harmless target, first clue.
- 4–12 min: find fallen ranger, investigate lake cabin; two parallel discovery threads.
- 12–24 min: woodland path, relay station puzzle, controlled enemy encounter.
- 24–35 min: reveal conflicting records, restore mountain lift, final deduction opportunity.
- 35–45 min: accusation and extraction via mountain pass; return of ambiguous NPC.
- 45–55 min optional: assist players, explore secrets, alternate clue routes.
No mandatory real-time deadline in Expedition. Storm progression reacts to milestones; timed challenges have assist mode. Postgame reveals evidence chain and each player's contributions.

## Player controls & feel (initial tunables; validate)
- Landscape: dynamic left thumbstick (also fixed option), right thumb look-drag, large fire, contextual interact, jump/slide. Aim-assist adjustable; shoulder toggle, camera sensitivity and invert Y. Avoid gyro dependency.
- Touch-safe: multitouch pointer ownership; no sticky inputs on interruption. Accessible tap alternatives for holds. Landscape safe areas; large touch targets; no required color distinction.
- Locomotion: body turns smoothly toward motion; while aiming, strafe and face aim direction. Initial walk 2.8 m/s, run 4.7 m/s, sprint 6.0 m/s; jump height ~0.85 m; 0.12 s jump buffer/coyote budget; responsive acceleration/deceleration. Initial camera spring 0.12 s, distance 3.8 m, pivot 1.5 m, FOV 72° horizontal target; tune with user tests. No excessive screen shake, optional camera bob off by default.
- Snow and ice: snow is visually soft but mechanically predictable; ice has lower braking and drift. Sliding toggles with clear skid cue and recoverable control. Slope-limited movement; safe ledges; automatic step-up. Long traversal optional sleds/mounts after the basic controller passes.
- Combat: fictional ranged weapons, clear wind-up/telegraphs and readable damage, aim assist, optional auto-fire only while enemy is deliberately targeted. Short encounters, readable silhouettes, no bullet-sponging or complex real weapon simulation. Initial kit one reliable short-range burst weapon plus one slower utility weapon; server validates fire cooldown, ammo, aim constraints and line of sight. Reload and resolution are stylized; impact feedback via sound, particles and UI, no gore. Use cover and movement as game abstractions.
- Health: small segmented meter; 100 game hp, tunable damage; clear downed state, revive hold 2.5 seconds, recovery checkpoint with time cost. No PvP in Expedition.
- Inventory: max 2 weapons + 3 utility slots; evidence separate and not dropped on death. One context action handles pickup/interact/revive. Interaction target must be server-validated.
- Physical props: kinematic or limited rigid-body puzzle objects, authoritative ownership, explicit handoff. Avoid unconstrained physics replication.

## Cooperativity
Three-player and four-player variants are equal-quality. Use team-wide objective state; personal evidence can be shared manually. A fourth player gets a parallel optional route, never an essential exclusive key. All roles interchangeable; no classes gated by ability. Parallel discovery creates talk, not busywork. Shared discoveries are visible diegetically (lights turn on, gate opens, storm clears), with concise feedback.

### Set pieces
- Frozen lake: players cross slippery ice, follow tracks while another investigates the cabin; sunlight gives way to haze.
- Observatory: two consoles and a movable prism (one player can operate both if a teammate disconnects); an authored visual signal opens a route and exposes a contradiction.
- Woods: reindeer wanders; guide rather than harm it to retrieve a lost satchel; optional mounted traversal later.
- Bridge: cooperate to carry a broken mechanism component to restore a passage, then defend the area from stylized hostile NPCs.
- Refuge accusation: examine evidence, select culprit/motive/supporting facts and vote; no clicking random suspects until success. Feedback points to unresolved evidence rather than revealing answer.

## HUD
Off-center third-person shoulder camera; clean reticle, contextual action, segmented health, ammo, short objective, tiny teammate markers only when useful. Evidence notebook is a separate overlay opened intentionally, with pause-safe controls; never interrupt combat without consent. Map is a stylized learned topographic sketch, not a permanent giant minimap. Minimal monochrome HUD with selective amber accents.

## Player-facing audio
Sparse original ambient music, wind, ice creaks, snow footsteps, distant bell, contained combat feedback; ominous cues grounded in observable world events. Voice optional and subtitled. No copyrighted music or assets without permission.

## Experience quality
- New player can move, look and interact in under 60 seconds without reading a long tutorial.
- Players spend more time moving/interacting than reading menus; no more than 30 consecutive seconds of mandatory text.
- A 3-person family can independently explain why the culprit is guilty after the reveal.
- 4 players never need identical hardware; reconnect to same character.
- At least two moments of meaningful cooperation and one memorable scenery reveal in every chapter.
- Combat is meaningful but not oppressive; protect peaceful exploration beats.
