# 08 · Physical device and playtest report template

Use on Gate A and every release candidate. Empty cells mean untested, not passing.

Build: ___  Engine/template version: ___  Commit: ___  Renderer: ___  Test date: ___
Deployment: ___  Network / test conditions: ___  Scene/seed: ___  Measurement tool: ___

| Device/OS/browser | Cold load | Warm load | Median FPS | p95 frame time | 15m thermal/context loss | Reconnect | Verdict |
|---|---|---|---|---|---|---|---|
| Phone 1 (slowest) | | | | | | | |
| Phone 2 | | | | | | | |
| Phone 3 | | | | | | | |
| Phone 4 | | | | | | | |

Record actual controls and player feedback. If no physical device is available, mark blocked and identify simulation/emulation separately. Use the same scene, render quality and Wi-Fi setup for comparisons. Record approximate measured download bytes, peak draw calls, visible triangles, network RTT/rate and memory where observability permits.

## Network checks
- 3 clients and 4 clients join same room; fifth denied gracefully.
- Move and shoot while peers move; compare server and client state.
- Disconnect one player, reconnect with token, no duplicate avatar.
- Suspend tab for 30s and resume; no sticky touch input or leaked secrets.
- Simulate latency/jitter and disconnect; server validates unknown target/id, duplicate input, out-of-range interaction, invalid fire, unauthorized fact.
- Inspect client package and captured traffic: no undiscovered case truth or other player's private objective.
- Verify room restart, expiry and error UI.

## Fun test (observe real humans)
1. Can each player independently move, look and interact in 60s?
2. Do they explore voluntarily before the first objective?
3. Is aim comfortable on a phone? Is movement satisfying without shooting?
4. Are family members communicating, coordinating or joking instead of staring silently at separate screens?
5. Do players understand how the clues support the accusation?
6. Any long dead air, unreadable scene, repetitive task, unfair fight or inaccessible control?
7. Can a disconnected or downed player participate again?
8. Did the visual contrast between tranquility and sinister events land emotionally?

Collect raw notes and prioritized changes. Do not equate automated success with fun.

## Gate record
PASS / FAIL / BLOCKED: ___
Evidence and captures: ___
Unresolved issues: ___
Next action and owner: ___
