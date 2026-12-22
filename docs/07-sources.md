# 07 · Technical references
Reviewed 2026-12-22; exact engine/library versions must be pinned in Gate A and tested against actual devices.

- Godot stable, web export: https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html — single-thread web export, iOS compatibility, WebGL2 Compatibility renderer, PWA options, browser network APIs, background throttling and audio restrictions.
- Godot iOS export: https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_ios.html — macOS/Xcode workflow and native deployment.
- Godot high-level multiplayer: https://docs.godotengine.org/en/stable/tutorials/networking/high_level_multiplayer.html — peer-based networking and RPC model.
- Godot headless/dedicated server: https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_dedicated_servers.html — headless export and server package.
- Unreal Pixel Streaming: https://dev.epicgames.com/documentation/unreal-engine/pixel-streaming-in-unreal-engine — server-rendered frames/audio streamed to clients via WebRTC.
- Three.js WebGLRenderer: https://threejs.org/docs/pages/WebGLRenderer.html — WebGL2 baseline.
- Three.js GLTFLoader: https://threejs.org/docs/pages/GLTFLoader.html — GLB format pipeline and extensions.
- Rapier character controller: https://rapier.rs/docs/user_guides/javascript/character_controller/ — kinematic motion/collision handling.
- Colyseus: https://docs.colyseus.io/ — authoritative multiplayer rooms, state sync, reconnection and transports.
- Capacitor iOS: https://capacitorjs.com/docs/ios — optional native wrapper if web-stack fallback selected.
- Codex custom agents: https://developers.openai.com/codex/subagents — project-scoped TOML definitions and agent schema.
- Codex AGENTS.md: https://developers.openai.com/codex/guides/agents-md — instruction discovery and project conventions.
