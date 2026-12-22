# 02 · Architecture and engine ADR

## Decision (conditional)
Primary: Godot 4 stable, GDScript, Compatibility (WebGL2). Use Godot's scene editor, AnimationTree, NavigationServer3D, CharacterBody3D, physics, resource pipeline and PWA export. Use a single-thread web export initially. Pin exact release and export template version after Gate A. Avoid C# for web; use same gameplay implementation for native iOS when needed.

Unreal: excellent native production, but not the right low-overhead browser-first choice. Official Pixel Streaming runs server-rendered frames via WebRTC; four independently rendered clients would increase GPU hosting and complexity.

Fallback: Three.js WebGLRenderer + TypeScript + Rapier WASM; Vite PWA; Colyseus authoritative Node rooms. Use GLB, authored colliders and nav graph from Blender. Build kinematic movement, animation blending, camera, scene tools and input yourself. Introduce Rust (e.g. wasm-bindgen or an Axum/Tokio service) only after profiling a genuine bottleneck; no speculative cross-language networking or engine rewrite. Both Godot and Three.js use WebGL2 for the proposed web builds; a switch is not proof of speedup.

Native alternative: Godot iOS export on macOS/Xcode, same WebSocket protocol. If browser PWA doesn't meet minimums, compare a reduced benchmark and Three.js prototype against native. Require stakeholder approval if abandoning instant QR play. Capacitor is an optional web wrapper only for the fallback; still test WKWebView compatibility, distribution and device performance.

## Production topology
    iOS Safari / PWA (3–4 clients) ── HTTPS static assets ── Caddy
                                 └── WSS room connections ── Caddy ── headless Godot server
    Headless server: shared core simulation + authoritative case logic + public & private replication
    Server only: case truth, NPC decisions, validation, match timers, secrets
    Static client: visual assets, shared public content, inputs & presentation
    Optional later: small lobby API + SQLite/PostgreSQL for durable sessions; unnecessary for first room prototype.

Use one lightweight Linux VPS/container (fits user's existing VPS/Coolify workflow), no GPU or external LLM. Reverse proxy TLS, explicit WebSocket upgrade, same-origin client/server, restrictive origin check. QR joins HTTPS app with opaque room code. Host manages start, not truth. One process may manage multiple room scene instances only after isolation test; MVP can use a single room per process. No publicly indexed lobby. Room code rate limits, short-lived unpredictable reconnect token, room capacity 4, explicit ready states. No account or PII required. Never implement plaintext auth or send private role data in URL.

## Runtime responsibilities
- Server fixed simulation 30 Hz initial; clients render independently aiming 60 fps. Inputs sampled at 30 Hz, sequenced. Snapshot initial 10–15 Hz; profile network/CPU. WebSocket is ordered TCP; avoid huge asset transfers over game socket; stale queued intents must be rejected.
- Use WebSocketMultiplayerPeer or explicit WebSocketPeer protocol (choose one in spike; native and web must match). Prefer peer-specific RPCs for private events. Godot high-level protocol is Godot-to-Godot; don't assume a generic Node client interoperates.
- Client local predicted movement; reconciliation by last processed input sequence and server transform. Remote avatar interpolation buffer ~100ms, bounded extrapolation then freeze. Do not rely on deterministic physics across platforms. Server owns colliders and simulation.
- Server validates interaction distance, line of sight, state, current room membership, item ownership, cooldown, bounded input magnitude and sequence. Damage/health/ammo/inventory/door/quest state authoritative. Clients may show speculative effects, never irreversible transitions.
- Reconnect 90s grace initial: restore identity using opaque token, clear stale inputs, send filtered baseline + sequence + event cursor and private state for that player only. Pause/assist if party loses required participant. If timeout expires, reassign critical clue access and release owned props.
- Avoid full scene replication for hidden evidence: server visibility filter, targeted messages, public snapshot no killer ID/private objectives, no undiscovered case truth in downloaded resource packs. Log redacted diagnostics. Server truth content must be excluded from client export and build audit.
- Host start/leave/quit lobby and room lifecycle: CREATED → LOBBY → LOADING → IN_GAME → RESOLUTION → ENDED; server expiry, explicit disconnect grace. Soft recovery from tab suspend.
- Session snapshots: initial in-memory, graceful end; no "saved game" claims. Later persist event log/checkpoints by room if recovery from server process restart required. Never persist full secrets in client cache.

## Message contract (v1 draft)
Version each message envelope. Stable entity IDs, bounded numeric values, validated enum/type/size, monotonic server tick. Reject unknown versions safely. Example fields:
- Join {room_code, display_name, build_version}; auth result {player_id, reconnect_token, phase}.
- Input {seq, tick, move_x, move_y, view_yaw, view_pitch, actions_bitmask}; server clamps, deduplicates, rate limits, discards stale.
- Interact {request_id, target_id, action_id}; Fire {request_id, input_seq, aim}; client never supplies target or damage.
- Snapshot {tick, ack_seq, public_entities, public_objectives, weather_id}; public entities include allowed transforms, pose, visible state.
- PrivateFact {event_id, fact_id, presentation_key}; PrivateObjective {player_id, objective_id, presentation_key}; send only to recipient.
- ShareFact {fact_id, request_id}; verify actual possession, broadcast published fact only.
- Vote {suspect_id, motive_id, evidence_ids, request_id}; server resolves once.
- Error {request_id, code}; no sensitive detail. All state events idempotent and ordered.

## Layout planned after Gate A
    game/project.godot
    game/scenes/{bootstrap,ui,world,characters,props}
    game/scripts/{core,player,combat,interaction,net,case,npc,weather,ui}
    game/assets/{models,materials,textures,audio,animations}
    game/public_content/{localization,world_metadata}
    server_content/{cases,truth,npc_rules}    # excluded from client exports
    server/{launcher,room_manager,deploy}
    tests/{unit,integration,fixtures,device}
    tools/{asset_validation,case_validation,benchmark}
    infra/{Dockerfile,Caddyfile,compose}
    docs/
    .codex/agents/

Use dependency injection for input, time, seeded RNG and transport. Pure case rules decoupled from scene nodes; IDs not fragile node paths. Signals for presentation, typed GDScript where helpful, explicit state machines, runtime owners. Separate exports for web client and headless server. Unit test pure rules and integration test dedicated server 4 simulated clients. Never blindly use RPC any-peer without authentication and input validation.

## Asset & frame budgets (targets, not measured)
Web baseline on weakest family device: sustained >=30fps 15 min scene play, 60fps target on capable phones, p95 frame time <=33.3ms minimum, avoid memory kill/context loss. Initial download target <=30 MiB compressed; usable within 15s on measured household Wi-Fi. Adjust after measured baseline. Approx 100–180k visible triangles and <=100 draw calls median target, instanced trees/rocks/grass, 1 directional shadow light with short distance, baked AO/vertex coloring, fog, low-res shadows and fixed texture atlas. Max 4 animated player avatars + 6 nearby NPCs initially. Use dynamic render scale tiers; don't claim universal performance. Monitor memory, thermal throttling, input latency, cold/warm loads, bandwidth. Keep UI readable at internal render resolution < native screen.

## Browser specifics
Gesture to start audio; orient via UX prompt if landscape lock unsupported; viewport resize/safe area; suspend/resume and network recovery; no required background networking; PWA offline shell does not mean offline multiplayer. Cache versioned static assets; never cache private state or API responses in service worker. Handle WebGL context loss with recovery prompt, return to room if possible. Test mobile Safari and any Android Chrome in family. HTTPS deployment only.
