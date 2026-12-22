# Wire protocol v1 (Gate A)

Transport: one WebSocket per client, text frames, one JSON object per frame, `{"v":1,"t":<type>,...}`.
Client frames over 2048 bytes, unknown types, bad versions or malformed fields are rejected; 20 violations close the
socket (4008). More than 90 frames in one second also counts as a violation. The client never sends a position, a
target or a damage value.

## Client to server
| t | Fields | Notes |
|---|---|---|
| `join` | `room`, `name`, `build`, `token?` | First frame, within 5 s. `token` reclaims a held seat. |
| `in` | `c: [[seq, mx, my, yaw, pitch, buttons], ...]` (1 to 8), `rt` | `seq` strictly increases; mx/my in [-1,1]; `rt` = server tick being rendered, clamped to 250 ms of rewind. |
| `act` | `req`, `target`, `action` | Context action. Server checks distance and line of sight. |
| `ping` | `n` | Echoed. |
| `perf` | bounded numeric samples | Written to the server's benchmark log, never replicated. |

Buttons: 1 jump, 2 slide, 4 aim, 8 fire, 16 walk, 32 sprint, 64 reload.

## Server to client
| t | Fields |
|---|---|
| `welcome` | `id`, `token` (to this client only), `tick`, `rate`, `snap`, `world` |
| `s` | `k` tick, `a` last processed seq, `me` full own state, `p` players, `n` npcs, `w` world flags |
| `ev` | `e` list of events (shot, hit, npc_down, respawn, join, leave, flag) |
| `res` | `req`, `ok`, `code` |
| `pong` | `n`, `k` |
| `err` | `code`: `bad_room`, `room_full`, `version`, `bad_join`, `bad_msg`, `replaced`, `rate` |

## Rules
- Simulation runs at 60 Hz on both sides; inputs are sent as pairs (30 frames/s); snapshots go out at 15 Hz.
- Movement is command-driven: the server steps a player once per received command. A token bucket (60/s, burst 30)
  bounds how fast commands can be spent, so sending faster does not move you faster. After 250 ms without commands
  the server steps the player with neutral input.
- A dropped client keeps its seat for 90 s. The token is 128-bit random, single seat, and rotates on every join.
- Seats: 4. A fifth join gets `room_full`.
