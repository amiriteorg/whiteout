# 06 · Agent team and work operating model

The eight configs under .codex/agents are project-scoped Codex custom agents. Each contains name, description and developer_instructions; inherits model and permissions. They are definitions, not currently running processes. Codex loads root AGENTS.md; custom agents are invoked by name in a compatible Codex client.

| Agent | Owner and responsibility | Evidence |
|---|---|---|
| technical_director | architecture, contracts, integration, exports, milestone gates | ADR, runnable build, concrete test reports |
| movement_combat | third-person controller, camera, aim, game weapons and health | repeatable controller tests, touch capture |
| network_server | authoritative simulation transport, lobby, reconnection, secret isolation | 3/4 client network tests, leak checks |
| world_art | original environment, models, materials, animation and scene kit | gameplay captures, budgets, provenance |
| mystery_narrative | mystery truth, clues, dialogue and localization source | dependency graph, fairness proof, valid case |
| systems_ai | bounded NPC agents, interactions, puzzles, progression, weather | deterministic fixture tests, recovery paths |
| mobile_ux | controls, lobby HUD, evidence UI, accessibility and PWA UX | real-device usability captures, fail states |
| qa_performance | adversarial validation, regression, mobile performance and release gates | measured results and blockers |

Main agent acts as producer/integrator; technical director may delegate only when main authorizes. Main must not assume a configuration exists in every host. With no custom-agent support, use the same role descriptions as bounded task prompts.

## Workflow
1. Main selects the milestone, assigns contracts and write paths. Identify dependencies and non-goals. Pre-commit changes safe in separate worktrees; coordinated asset files are single-writer.
2. Exploratory agents first when uncertainty (platform API, benchmark). No independent architecture rewrites.
3. At most three active specialist writers; main reviews and resolves overlap. No agent changes shared protocol or schema without a reviewed contract proposal.
4. Each agent writes tests for domain functionality. QA independently reproduces failures and reports evidence.
5. Main merges only after gate criteria met; never merge failing milestone silently. Record decisions and update roadmap.
6. User-facing checkpoint every milestone includes real build state and actual screenshots or video, not generated image as running game.

## Ticket template
ID / goal / allowed paths / contract inputs and outputs / non-goals / dependencies / tests + measurable acceptance / expected artifact / handoff. Agent reports: what changed, test commands + observed result, known limits, integration notes.

## Boot prompt
"Read AGENTS.md and docs/05-roadmap.md. Implement Gate A ONLY. First technical_director fixes interface and version plan. Delegate movement_combat, network_server, world_art as independent work in agreed write paths. Then qa_performance checks with physical phones if available and records actual results. Reconcile contract changes centrally. Do not start full case or claim performance without measurements. Return runnable local build commands and a gate decision."

## Game AI versus dev agents
The runtime NPC agents are state machines/behavior selectors under systems_ai; story agent owns authored knowledge. Dev agents are engineering workers; they don't ship into the game or run an LLM on players' devices.
