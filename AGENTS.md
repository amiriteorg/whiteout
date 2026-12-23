# AGENTS.md — WHITEOUT

## Mission
Build one small, exceptionally polished 3–4-player third-person winter action mystery. Beautiful painterly low-poly scenery and sinister mechanics; not a Christmas-party minigame or generic horror shooter. The project is currently a blueprint; don't claim implemented features until verified.

## Read first
- `README.md`, `docs/01-game-design.md`, `docs/02-architecture.md`, `docs/05-roadmap.md`.
- Interface: `docs/04d-interface.md`.
- Art and anything visible: `docs/04a-art-direction.md`, then `docs/04b-ancient-wilds.md` and `docs/04c-dark-side.md` and `docs/04e-gameplay-direction.md` (the owner's briefs; they override 04, the later ones the earlier).
- Read the relevant domain document and agent's owned paths before writing.
- The current milestone and its acceptance gates are the scope. Do not silently enlarge it.

## Non-negotiables
- Browser-first, landscape mobile; test on the slowest available physical phone. Native iOS is fallback, not an untested promise.
- Godot 4 + GDScript Compatibility initially. Exact release/template hashes recorded after spike. No C# in shared web game. No second runtime or Rust service unless a measured bottleneck warrants it.
- A headless server decides outcomes. Clients send intent; never trust client damage, role, inventory, clue ownership, or objective completion.
- Private roles and case truth must never reach uninvolved clients or public downloadable content. Keep authored server truth separate from public scene assets.
- Fully authored evidence and puzzle solutions. NPCs use bounded state machines; no invented clues via LLM.
- Violence is stylized and low-poly: crimson chips, stains and breaking figures as `docs/04c-dark-side.md` describes, never realistic gore or anatomy, and it can be turned off. Family co-op is default; betrayal only with explicit lobby opt-in. No eliminated player waiting for the remainder of a session.
- Use original models, designs, textures, sounds and scenes. References are mood inspiration, not source meshes or copied levels. Track asset provenance.
- Movement and camera quality outrank features. No giant UI panels over the world; clear touch controls and accessibility.
- Keep the worktree clean; avoid overwriting unrelated edits. Respect task write boundaries.

## Execution
The main agent owns sequencing, contracts, integration, and final acceptance. Delegate independent bounded tickets only when explicitly asked or authorized by this file for an implementation milestone. Maximum three active specialist writers plus main; one owner per file/scene; use separate worktrees/branches where supported. No agent merges its own work or deploys without authorization. Review results and run the relevant tests before integration.

Each ticket includes goal, allowed paths, dependencies, interface contract, proof required, non-goals and acceptance criteria. Report: summary, changed paths, tests and actual results, screenshots or performance capture if applicable, remaining risks, next handoff. Never fabricate results or weaken a gate.

## First task
Run Gate A: create a graybox with a controllable character, mobile controls, stylized scene, headless WebSocket room and four-device test. Establish engine/versions, startup time, memory, frame-time, thermal behavior, latency and reconnection. Stop for a decision if Gate A fails rather than committing to a full production stack.

## Review checklist
- Correctness, server authority, secret data isolation, reconnect, failure handling.
- Touch controls, motion comfort, visual readability and mobile performance.
- Game can advance after a player disconnects, misses a clue or dies.
- No missing asset license or copied proprietary game design.
- All advertised functionality is tested; limitations documented.
