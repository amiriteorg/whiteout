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

Optional `welcome.resumed` is true when the host reattached a reserved seat.
The live client can keep its explored map for that seat in the same valley.
A new game sends false. Older hosts omitting it start with a blank map.

The optional `welcome.story` identifies this room’s current case. The baseline
and each change include a separate `stories` message with `selected` and
`cards: [{id, title, text}]` in the recipient’s language. The lobby seat list
is unchanged. Only the lobby leader can send `act` with `target: self`,
`action: story`, `arg: <card id>`. The host accepts only its own card ids,
clears readiness on a change and sends fresh objectives. During play the
choice is locked. After an ending, `again` with `arg: lobby` returns the party
to the lobby with the other case selected. An empty argument keeps the
original immediate restart of the current case.

On departure from the lobby each connected seat receives one `opening` with
`name`, four localized `lines` of `{text, view?}`, and `until` (server tick).
An optional shot name (`crossing`, `windows`, `line`) selects an alternate camera. Neither
`welcome` nor the reconnect baseline replays it. The client sends `act` with
`target: self`, `action: skip` on a skip or at the end of the sequence. While
watching, movement is acknowledged and discarded, interactions are blocked and
damage is ignored. Protection ends separately for each viewer on skip, rejoin
or the host's deadline, whichever comes first.

On a case stage change the party may also receive `chapter` with `id` (the
new stage), `title` and `text`. Only the chapter reached is sent. A private
recording does not trigger a public chapter until the evidence is shared.
The optional event `["windows"]` starts a seven-second local light and sound
effect near the lodge. It carries no evidence and is never replayed on join.
There is no replay on reconnect.

Movement replay in `s.me` uses zero-based indices. Bit 5 of the flags at index 7 means
releasing Jump can still shorten this ground jump. Optional index 23 is the remaining
slide buffer in ticks. Missing bits and fields default to zero. For wing effects, bits 6–9
at index 7 and bits 19–22 of public player flags (`s.p` row index 9) carry the same
clearance (0 for no spray, otherwise 1 plus the number of 20 cm steps above the surface).
Bit 10 in the private flags and bit 23 in public flags show a landing flare.

Team abilities use the existing Jump, Slide, Dash and spell inputs. The server checks both seats on
each command. Optional `s.me[24]` is the movement aid for replay (0 or absent for none, 1 for
a braced jump, 2 for a wing slipstream). A jump consumes the boost. Optional `s.team` is a
hint for the recipient only (`brace`, `jump`, `follow`, `wake`, `lead`, `veil`, `air`). Clients send neither field.

A paid wing dash sets bit 12 of the `fx` mask in addition to the dash bit. For each
eligible follower the server broadcasts `["tailwind", leader_id, follower_id]` in `ev.e`
for the light passing between the wings. Optional `s.me[25]` gives the remaining
tailwind ticks (0–18, absent means 0). Only the server grants this push. Prediction
spends it along the follower's heading and cancels it on braking or leaving the slipstream.

When different players overlap White Veil and Updraft, the room broadcasts
`["snowcloak", x, y, z, radius, height, seconds]` in `ev.e`. The column hides anyone inside
for the overlap of the two spells. Hunters lose them for four more seconds on exit.
Optional `welcome.wind` lists active `air`, `snowcloak` and `veil` events with remaining durations
so reconnecting clients restore the same lift and effects. Missing means an empty list.

Added since, for what hunts the party and for the chests. Who is told is part of the contract:
| Message | Goes to | Fields |
|---|---|---|
| `s.c` | whoever it is after; everybody within 110 m once it comes | `[x, y, z, yaw, state]`, state 1 watching, 2 calling, 3 coming |
| `lure` | only whoever it is after | `x, y, z, s` seconds, or no fields when it goes out |
| `signs` | **only the one inside the ring** | `order`: three sign numbers. Sent just before `held` |
| `welcome.snare` | everybody who joins while somebody is held | `id`, `at` as in `held`; `order` only to the one inside |
| `ev` `comes` / `goes` | everybody | `[id, x, y, z]` / `[x, y, z, how]`, how: `""`, `driven`, `struck`, `taken` |
| `ev` `held` | everybody | `[id, x, y, z, stones, got]`: which sign each of the six stones carries, never the order |
| `ev` `sign` / `cracks` / `freed` | everybody | `[stone, got, right]` / `[share]` / `[id, how]`, how: `signs`, `broken`, `thawed`, `lost` |
| `welcome.flames` / `ev` `flame` | everybody | how many of the seven burn / `[burning, why, id]`, why: `snow` (left lying), `ice` (left in the ring), `chest`, `signs` |
| `end.night` | everybody on the last page | Optional array of localized `{text, args}` sentences. Format in order with the supplied names. Only the number of uncollected memories is disclosed. |
| `end` with `outcome` `lost` | everybody | the seventh is out: `chain` is empty, no `culprit`, `out` is `[why, id, name]` for each flame lost |
| `act` `stone_0`…`stone_4` `strike`; `first` `listen` | client | strike a bell stone on the lake; put a hand on the First's stone, or take it away again. Refusals: `too_early` (no name said yet), `range`, `resting`, `taken` |
| `welcome.skipping` / `ev` `skipping` | everybody | Optional row `[players, filled, score, due, jumped]`. Filled and jumped are circle bit masks. Due is the server tick of the high bell or 0 between attempts. Score 3 retires the rings. No new player commands. |
| `ev` `chest_rise` | everybody | One open chest row in the same format as an entry in `welcome.chests`. Its contents still require a nearby `open`. The earned page is a shared `fact` of category `orm`, included on return. |
| `welcome.first` | everybody | `{state, struck, bound, left}`; state 0 listening, 1 up, 2 on its knees, 3 over |
| `ev` `first` | everybody | `wake id`, `ring stone id`, `hold stone 0..1`, `bound stone count`, `loose stone count`, `kneel seconds`, `hush 0..1`, `hand id 0..1` (-1: nobody), `rise`, `quiet`, `end how id` |
| `ev` `snuffed` | everybody | `[id, seconds]`: a Drifter has taken this player's light |
| `ev` `bleed` | everybody | `[id, open, by]`: a deep wound has opened (1) or is no longer open (0). `by`: the friend who helped, -1 nobody, -2 there was nothing left to bind |
| `ev` `bind` | everybody | `[id, fifths]`: how far the wound has been bound |
| `end` with `outcome` `sleep`, `listen`, `broken` | everybody | the First's three endings: also `after` (what became of the case) and `who` (the name for the `%s` in `text`) |
| `act` `sign_0..5` `touch` | from a client | refused with `range` from inside the ring |
| `ev` `chest_at` / `chest_open` | everybody | state of a chest being worked on / `[id, quiet]` |
| `obj.marker` | each reader | The landmark can change within a stage as this reader finds or receives a paper. Others get the same directions only after sharing or finding it themselves. |
| `obj.body` | everybody | Whether the fixed figure and footprints on the ice are present. Defaults to true. |
| `board.question` | at the board | Optional translated question for this investigation. |
| `fact.category` | holder or party once shared | Also accepts `signal` and `keepsake`. Like `memory`, a keepsake is personal and stays off the voting sheet. |
| `obj.traces` | everybody, including on reconnect | Additional case spots keyed by id, each `[x,y,z,yaw]` on the ground. No clue contents. |
| `act` with `action: "examine"` | from a client at the spot | Empty `arg` inspects. For a lock, send the digits as a string, `talent` or `force`. The host checks reach, power, party discoveries and the actor's talent as appropriate. Refusals: `locked` until the relay runs, `too_early` while something else has to be found first, `range`. |
| `lock` | examiner only | `spot, title, text, digits, clock, talent, reply`. Empty talent means unavailable. Reply is empty, `missing` or `wrong`. A successful attempt sends the usual private `fact` instead. |
| `ev` `forced` | everybody | `[spot]` for the sound of breaking a lock. No answer or fact is broadcast. |
| `conflicts` | everybody after sharing or pinning, also on reconnect | `pairs` is the current list of `{id,left,right,text,pinned}`. Both fact ids must already be shared. |
| `act` with `target: "board"`, `action: "pin"` or `"unpin"` | from the journal, anywhere | `arg` is a public pair id. Idempotent. Pins affect everybody's board. They do not select evidence for a vote. |
| `act` with `action: "vote"` | voter to host | `target: "board:<n>"` binds `arg: "yes"` or `"no"` to the displayed proposal. A late reply returns `no_vote`. Older clients can still use `"board"` for the current vote. |
| `vote` | everybody, and whoever joins while it is open | `open` 1: `n` (counts proposals; the same accusation put again has a new one), `by`, `suspect`, `motive`, `evidence`, `yes`, `need`. Somebody who is down may still answer. |
| `end` after a reconnect | whoever joins once the night is over | the same last page again, sent with the baseline |
| `hint` | per player, once after three minutes without progress on a lock | `name, text` for a subtitle and the journal. Only a holder sees a reminder about an unshared clue. |

## Rules
- Simulation runs at 60 Hz on both sides; inputs are sent as pairs (30 frames/s); snapshots go out at 15 Hz.
- Movement is command-driven: the server steps a player once per received command. A token bucket (60/s, burst 30)
  bounds how fast commands can be spent, so sending faster does not move you faster. After 250 ms without commands
  the server steps the player with neutral input.
- A dropped client keeps its seat for 90 s. The token is 128-bit random, single seat, and rotates on every join.
- Close code 4010 from a client means its player chose to leave: the seat, the hero and what they had found are free at once. Any other
  close holds the seat. `ev` `leave` is `[id, left]`, `left` 1 for a goodbye.
- Seats: 5. A sixth join gets `room_full`.

Creatures that can be befriended are one table, `game/scripts/npc/beasts.gd`, and both sides need the same one: the motor reads how each
carries its rider from it. The mount number (`s.me[15]`, 0 on foot, 1 elk, 2 owl, 3 winter wolf, 4 bear, 5 lynx, 6 manta, 7 guardian, 8 reindeer,
9 musk ox) goes in the public flags (`s.p` row index 9) with its two lowest bits at 13–14, where the elk and the owl always were, and
its two highest at 25–26. The client sends nothing new: `act` with `ride` makes a friend of a wild one that trusts the player and gets onto
one that already is, and Dash in the saddle asks it to protect its rider. How that ended, who trusts whom and what a blow did is the server's business.
Animal rows may carry two more states at the end of the list, `BITE` and `LIMP`.

Optional `welcome.friends` is a list of `[animal, player]`. Optional `s.court` is for the recipient only: `[animal, share]`, how much of the trust
the nearest wild one asks for they have (0–1). New events in `ev.e`: `["friend", player, animal]`, `["unfriend", player, animal]`,
`["growl", animal]`, `["yelp", animal, 1 when it has to rest]`, `["mended", player, animal]`, `["ram", player]` and
`["protect", player, animal, x, y, z, seconds until the next]`. A client that knows none of them still plays; it only doesn't show them.
