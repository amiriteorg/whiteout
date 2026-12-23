<img src="game/icon.png" width="96" height="96" alt="">

# WhiteOut: Zeroes Journey

A winter murder mystery you play with friends. An expedition leader is dead in a frozen valley, a storm is coming, and one of
four people knows why. Explore on foot or on the wind, follow tracks, fight what waits in the trees, compare evidence
and name the killer.

Third person, 1 to 5 players, built in Godot 4.8 for desktop and phone browsers with an authoritative server.

**Status: in development.** See `docs/gates/` for what has been measured and what hasn't.

> **Spoilers:** `docs/03-mystery-and-ai.md`, `content/` and `server_content/` contain the full solution.

**Playing tonight?** [docs/PLAY.md](docs/PLAY.md) has hosting, heroes and controls, without spoilers.

## Run it
```sh
tools/setup_toolchain.sh   # pinned Godot 4.8 into .toolchain/ (macOS arm64)
```

## Layout
| Path | What |
|---|---|
| `game/` | Godot project (client and shared simulation) |
| `server_content/` | Case truth, read only by the server, never exported |
| `tools/` | Asset generators (Blender), builds, checks |
| `docs/` | Design, art direction, contracts, decisions |
