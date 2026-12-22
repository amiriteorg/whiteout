# 03 · Case engine, clues, NPCs and sinister systems
**Spoilers for draft case The Silent Relay.** Do not ship this document with client build.

## Narrative concept
A snowbound expedition in a remote alpine valley. Leader Aksel is dead. Four local NPCs hold competing stories: Mira (relay keeper), Ivar (guide), Runa (healer), and Soren (quartermaster). A hidden archive reveals that the expedition was diverted for profit. The team discovers the deception and confronts whoever is responsible. This is authored fiction; the murder has no graphic depiction or realistic procedural detail.

Case draft's intended solution: Mira deliberately caused Aksel's death to conceal the falsified relay logs and diverted expedition supplies. The accusation requires **three independent fact categories plus direct corroboration**: identity, motive, contradiction and a protected witness record. Ivar's disputed whereabouts and Runa's secret departure are innocent red herrings with an explanation. Soren's bookkeeping error is unrelated. Do not imply motive alone establishes guilt. The actual reveal should be carefully scripted and playtested for fairness.

### Evidence structure
- E01: found ranger's journal identifying a prearranged relay meeting with Mira (identity).
- E02: sealed station archive showing altered manifest under Mira's authorization (motive).
- E03: radio transcript contradicting Mira's claim she had already left (contradiction).
- E04: inventory duplicate clarifying Soren's innocent error.
- E05: Ivar's route marker and witness note establish an alternate explanation.
- E06: Runa's travel note clarifies her departure.
- E07: delayed backup of E01 at refuge.
- E08: duplicate of E02 at storage office.
- E09: alternate transcript at mountain office, duplicate of E03.
- E10/E11: protected witness recording and its archive duplicate explicitly resolve authorship of the meeting and the murder. The designer must ensure this is not just three suspicious circumstances. Never release an unsound case claiming guilt from circumstantial evidence alone.

## Data architecture
Case fixture under content/cases is a server-side design draft, not client-ready. IDs stable and canonical. Case fields: id, version, title, mode, suspects, facts, stages, initial accessible locations, requirement expressions (all/any), clue visibility, alternate paths, lines/localization keys, resolution requirements, fallback facts, outcome variants. Public presentation data exported separately through allowlist; never export solution, private role goals or hidden stage predicates to clients. Case validation: unique IDs, acyclic prereq graph, all essential fact categories reachable, duplicate fact routes, no deadlock under three-player mode or single disconnect; narrative review checks logic, truth fairness and linguistic quality.

## NPC agent model (in-game)
No LLM needed. Make each NPC a deterministic authored agent:
- Blackboard: last observed stimulus, last seen actor, suspicion, current task, health, conversation phase, knowledge IDs.
- Hierarchical state machine: ambient routine → curious → alerted → hostile/fleeing → recovered. Suspect NPC dialogue non-combat by default; hostile NPCs clearly telegraph.
- Behavior tree or utility selectors, low update rate 4–10Hz nearby; navigation via server navmesh, far agents idle or schedule-based. Never omnisciently detect players through walls. Predictable recovery if unreachable.
- Dialogue graph guarded by case facts and trust states; choices use authored truth/lie variants. Contradictions intentional and testable. NPC cannot invent evidence. Server logs chosen line IDs and relevant world events to support postgame reconstruction.
- Reindeer: idle graze, flee noise, calmly approach food, follow marked route. Simple pathfinding and obstacle avoidance. No critical clue trapped behind unpredictable animation; alternate satchel location if unreachable.
- Director: server tracks stage, player readiness, objective completion and recovery needs; triggers authored events and bounded hostile encounters; never modifies culprit or evidence truth mid-run. In co-op it adjusts help and encounter difficulty, not the answer.

## Systems
- Snow tracks are visual gameplay evidence: server stores sparse timed track samples near interactable investigation zones; client renders instanced decals/mesh patches. Weather fades tracks, but critical fact recoverable in backup. Limit lifetime & count. No full snow simulation requirement.
- Private objectives optional; initial cooperative ones: investigate a personal location, deliver an item, learn a fact; rewards are report titles, no economy. Later adversarial objectives separate mode.
- Evidence items have immutable truth record; scene copies can be moved only by authorized rules. Publish operation shares fact, not hidden metadata. Essential facts cannot become permanently inaccessible.
- Weather phases: clear → snowfall → whiteout → lull, milestone driven. Maintain visual navigation cues and accessibility. Do not let fog create unfair combat or erase all paths.
- Witness dialogue and attack triggers authored, replayable. Players can miss optional details, never the only critical path. No surprise betrayal in co-op.
- Accusation: team chooses culprit + motive + support fact IDs. Server checks complete predicate; gives partial guidance if missing category. Correct submission records resolution and unlocks extraction, wrong submission triggers authored corrective loop or alternate bounded outcome. Postgame shares truth and mentions alternate explanations.

## Test matrix
Three and four clients, all legal puzzle permutations, disconnect at every dependency, dead player owning a clue, concurrent pickup, failed accusation, shared clue duplicate, missing NPC testimony, weather cutoff, repeated requests, private event leakage, replay with same seed. Automated graph validator is a preliminary safeguard, not a proof of mystery quality.
