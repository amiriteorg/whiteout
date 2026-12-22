# WHITEOUT — Development Blueprint
Revision 0.1 · 2026-12-22 · Working title, not trademark/availability checked

A 3–4-player mobile third-person action mystery: beautiful winter wilderness, unsettling social dynamics, expressive movement, stylized combat, and a fair murder investigation.

This repository is a **planning and agent configuration starter**, not a playable game or deployed backend. Begin with the benchmark and first vertical slice; do not generate the full world before proving game feel.

## Start here
1. Read `AGENTS.md` and `docs/01-game-design.md`.
2. Read `docs/02-architecture.md` and execute Gate A in `docs/05-roadmap.md`.
3. Review the content contract and example case in `docs/03-mystery-and-ai.md`. **Spoilers for the first case**.
4. Use `docs/04-art-world.md` as the art/level contract.
5. Assign milestone tickets using `docs/06-agent-workflow.md`; project-scoped Codex custom agents are in `.codex/agents/`.
6. Run `python3 tools/validate_blueprint.py` to validate the included agent definitions and sample case dependency graph.

## Deliverables
- Game design, world design, architecture and production roadmap.
- Eight specialized Codex agent configurations; no model is hard-coded.
- A deliberately small sample case data fixture and structural validator.
- Source documentation and evidence for the engine decision.
- Tasks and test gates. No engine executable, meshes, sound files or actual networking implementation are included.

The design assumes players sit together, each has a smartphone, and players may talk in person. Browser is the first distribution target. Native iOS remains a fallback. No runtime LLM is required.
