# 05 · Milestones and acceptance gates

This is a scope and dependency sequence, not a delivery-date guarantee. The holiday deadline would warrant a much smaller demo; a full polished 3D game is a separate production effort.

## Gate A — Engine and actual phone proof (first)
Owner technical director; parallel movement, networking and art/benchmark tasks after shared contract. Create 90×90m graybox scene with representative assets/lighting, one controllable rig, one hostile dummy, three remote avatars, simplified collision and touch HUD. Web/PWA export single-thread Compatibility; headless Godot server via WSS.
- Test actual slowest available iPhone + other 2–3 household phones, cold/warm load, 15-minute movement/combat loop. Record device/OS/browser/Godot version, build size, FPS & p95 frame time, thermal behavior, reconnect, latency; never claim absent device tests.
- Minimum >=30 fps sustained, p95 <=33.3 ms target, no context loss/reload/OS kill, acceptable touch/camera feel, 4 clients connect simultaneously and reconnect after 30s tab suspend. Target <=30MiB compressed / <=15s on measured Wi-Fi, adjustable after baseline.
- If fail: profile, reduce render scale/shadow/geometry; retest. If still fail A/B Three.js+Rapier graybox with equivalent scene or native Godot. Choose only after evidence; user approves native-only tradeoff.
- Freeze engine version, renderer, export templates, protocol contract and actual budgets in ADR. Do not start mass asset creation before pass.

## M1 — Fun locomotion + shared space
Implement avatar state machine and camera, touch input, physics slopes, jump, slide, basic aiming/shooting, NPC damage, down/revive, 3/4 player lobby. Initial 3D art kit, animated scarf, footsteps. Test: every player can independently move for 10 minutes, interact together and see consistent state. No desync on ordinary reconnect or duplicate intent. Private case data not needed yet.
M1 exit: real device captures, movement playtest feedback, stable authoritative loop.

## M2 — Ten-minute vertical slice: The Silent Relay
One original case chunk: fallen ranger at cabin, discovery trail, two simultaneous threads, relay puzzle, small enemy encounter and accusation/reveal. At least one playable route and alternate recovery. Use server-only case truth, personal clue sharing and independent NPC testimony. 3-player and 4-player routes tested; all can progress after disconnect. Prioritize a memorable polished environment shot.
M2 exit: three/four humans complete without facilitator; no unwinnable state; evidence supports solution; user feedback on controls, atmosphere and fun.

## M3 — Complete Expedition
Expand 6 zones in original world. Finish 35–55 min authored narrative, 3 physical puzzle types, 6 key witnesses or actors, two/three combat beats, optional reindeer encounter, final extraction. UI localization DA/EN, accessibility, replayable recovery and session restart. Add music/ambient audio.
M3 exit: full 3 and 4 player runs, device thermal/performance budgets, all narrative paths, clear satisfying ending. User approves story and tone.

## M4 — Broken Trust (optional)
Separate lobby opt-in, private assignments, balanced 4-player traitor role, alternative 3-player rules, restricted post-death echo mode, reversible sabotage. Security tests for hidden role leakage and malicious intent. No permanent loss of essential clues. Test fairness repeatedly with humans.
M4 exit: no cheap early elimination, balanced duration, opt-in clear, spectator cannot spoil secrets.

## M5 — Release
Versioned HTTPS assets, WSS, room lifecycle, rate limits, error/reconnect handling, build reproducibility, deployment docs and rollback, debug logs redacted. PWA install optional, browser launch default. Native iOS export/TestFlight only on request, macOS+Xcode signing required. No public deploy without authorization.
Release checklist: physical phones, QR join, fresh start, offline/error path, full playthrough, 3/4 players, tab resume, content license report, no private truth in client package, smoke test after deploy.

## Tickets (first wave)
| ID | Owner | Deliverable | Depends |
|---|---|---|---|
| A1 | technical_director | engine pin, project skeleton, test scene interfaces | none |
| A2 | movement_combat | controller & touch camera + simple shot/impact | A1 contract |
| A3 | network_server | headless room + WSS + snapshot/reconnect | A1 contract |
| A4 | world_art | representative low-poly terrain, cabin, ice, 4 avatar meshes | A1 scale |
| A5 | qa_performance | device protocol, metrics & load/reconnect tests | A2–A4 |
| A6 | technical_director | integrate and record gate decision | A5 |
| B1 | mystery_narrative | authored case, logic proof, valid data, three/four fallback | Gate A |
| B2 | systems_ai | NPC state/nav, relay puzzle & stage director | B1 contracts |
| B3 | mobile_ux | lobby, evidence, minimal HUD, localization/assist | A2/A3 |
| B4 | qa_performance | 4 client end-to-end + narrative test matrix | B1–B3 |
| B5 | technical_director | playable slice review and next scope | B4 |

## Backlog deliberately excluded
Open-world procedural generation, survival hunger/thirst grids, large economies, scalable matchmaking, sophisticated LLM NPCs, custom engine, huge world, full physics destruction, vehicles beyond basic sled, cinematic cutscenes with motion capture. Revisit only after game is fun.
