# 09 · The adventure: gameplay and story plan

Owner's direction, 22 December 2026: "The look needs enhancing, ambience, the enemies movement and intelligence/attacks, better physics,
smoother flight and all the playable characters should have different abilities and skills. And plan the gameplay/story", then "Object
collision, particle physics, and more realistic shooting/more weapons bows crossbows spells shields and more. A real DND adventure with
fantastic graphics and exploratory story with enemies and mysteries to solve", then "Different maps/missions and up to 6 players in a campaign.
But optimised for 2-5 people. And a wizard/gandalf type character npc guiding the story along".

Where this differs from 01-game-design.md (no classes, two weapons, no RPG layer), this file wins. What stays: the server decides, the
evidence is authored, nobody is locked out of the case by who they picked, and beauty comes before menace. Blood, the lantern, wings and weather
follow `04c-dark-side.md`.

## 1. The adventure in one page

A party of up to six (built for two to five, playable alone) comes to a snowed-in valley to find Aksel, who led their expedition. He is dead on the ice with no wound. Someone in the hamlet
did it. Something under the lake made it possible.

You play it like a tabletop campaign: choose who you are, travel where you like, get into trouble, find old things worth carrying, talk to
people who lie, and work out what happened. Three questions pull you on, each opening the next:

1. **Who killed Aksel?** A murder with four suspects and evidence you can hold in your hand.
2. **What are the Still Ones?** They stood here before the railway. They don't hunt. They *listen*, and the relay's low tone woke them.
3. **What are they listening to?** It lies under the lake, and it has been asleep for a very long time.

The first question is about a person. The third is about whether you put right what that person broke.

## 2. What is really going on (server-side truth, never on a client before it is earned)

- The Listeners were the valley's first people. Something under the lake killed by sound: it heard a voice and came. They bound it by
  silence. Each winter, some of them stood still and listened for it, so that everybody else could speak. They never stopped.
- Three seals keep the hall closed: the **Sanctuary**, the **Eyrie** and the **Weir**. The magic you use (frost, wind, thread, echo) is what
  the Listeners left behind for whoever came to take their place.
- Mira sold the winter's fuel and medicine. Aksel found the manifest. She called him onto the ice and sent the tone. She believed it was a
  story that would frighten him. It wasn't.
- The tone did more than she knew. Each time it plays, fewer of them are listening.

## 3. The campaign

Five missions on four maps. Level, boons, relics, what you chose and who you accused are kept by the host and carried on. Every mission has a
beginning, a mystery and an end of its own, so a group can also play just one.

| # | Mission | Map | The question | New here |
|---|---|---|---|---|
| 1 | **The Silent Relay** | the valley (built) | Who killed Aksel? | the Still Ones, the seals |
| 2 | **The Far Country** | beyond the rim, grown new every time (built) | Where did the medicine sled go? | short jobs that change each game: find, escort, hunt, light the lamps; can be replayed for relics |
| 3 | **The Long Line** | the railway: a buried train, a viaduct, a yard under snow | Who bought the winter? | fighting along a train, moving cars, passengers who can be saved |
| 4 | **The Drowned Street** | the reservoir: a village under clear ice, a dam, the third seal | Why did the first village go quiet? | thin ice, light seen from below, the Drifters' home |
| 5 | **The Hall** | under the lake | What are they listening to? | the First, the endings |

**Party size.** Four seats in the first sessions (the owner's later word, `04d-interface.md`); the code carries six. Fights, health and puzzle timing are tuned for three and scale from one to six: more enemies before tougher ones, and never
more than two striking at one person. With one player the Wolf Spirit stands in for the friend who would have helped you up.

## 3a. Orm, the Wayfarer

The guide, as on `docs/concept/wayfarer.jpg`: weathered, long-eared, a slate-blue coat with an ivory hem, and a birch staff whose ring holds an amber
stone that burns. He is funny, tired and rude about the young, and knows more than he says. He never stands in your way and never gives an order.

- **What he does for play.** An amber light in the distance means Orm has been there: that's the way on, instead of an arrow. He opens each mission,
  turns up at its turning points, comments on what you did, trades relics at his fire and explains one thing at a time, when you need it.
  Ask him for help and he gives a nudge, then a hint, then the answer.
- **What he won't do.** He never names the killer: "I can tell you what killed him. I can't tell you who. Dead men are my trade, liars are yours."
- **What he is.** He is always just ahead, and gone when you look away. Someone will notice that this is how the Still Ones move. He was one of
  them, the only one who ever walked off his post. The hall has had one listener too few ever since. It was he who told Mira what a low tone does, as
  a warning to a child, thirty years ago. In mission 5 he offers to go back, and you decide whether to let him.

All his lines are written by hand, like the evidence.

## 3b. Shape of mission 1 (45–70 minutes for a party; an hour and a half if you wander)

| Act | What happens | New enemy | Ends when |
|---|---|---|---|
| **I. Silence** | Aksel's body, the cabin, the birch wood, first Still Ones. Free roaming. | Sentinel | You bring the relay back |
| **II. The tone** | They wake. The station's records, side quests in the hamlet, the three seals in any order, each guarded, each with a relic. Night falls. | Warden, Drifter | You hear the recording |
| **III. The board** | Back to the lodge. Name the killer with evidence. Right or wrong, the relay is still running. | Packs | The vote |
| **IV. The hall** | With all three seals open: down under the lake to the First Listener. Without them: the pass, the winch, the storm. | The First | You choose |

The seals are optional. A party that only wants the murder can finish at the pass, as now. A party that explored gets the hall and the
better endings.

**Endings**: *The relay falls silent* (solved, escaped) · *Nobody was ever charged* (unsolved) · *The valley sleeps* (solved, the First
stilled, relay off) · *Somebody has to listen* (one player takes the First's place; the others hear them on channel 4) · *All of them awake*
(the First destroyed by force: you win the fight and lose the valley).

## 4. Who you play

Six people, one for each seat. The first four are built; Edda and Tor come with the next art delivery, and until then two players may pick the same person.

Everyone runs, jumps, slides, glides, dashes, rides, uses Echo Sight and holds an Aurora Thread. Everything else differs. Each has a kind
of chest they open better than anybody, a starting weapon pair, one trait in how they move, one in what they notice, and two
spells of their own.

| | **Kira**, scout | **Eli**, cartographer | **Boden**, mechanic | **Silva**, guide |
|---|---|---|---|---|
| Plays like | rogue / ranger | wizard | fighter | druid |
| M / G / W / S | 0 / +4 / +2 / 0 | -1 / +1 / +4 / +2 | +4 / 0 / +2 / 0 | +1 / +1 / 0 / +4 |
| Health | 90 | 85 | 130 | 100 |
| Weapons | short bow, gust launcher | frost staff, gust launcher | axe and shield, crossbow | long rifle, short bow |
| Moves | sprints faster, two jumps in the air, cheap dash | snowsteps higher, breath returns faster | can't be knocked back, slides like a sled | glides furthest, feels rising air from further |
| Notices | tracks: Still Ones leave a trail only she sees | secrets and runes on Echo Sight, twice as far | mechanisms: opens caches nobody else can force | animals: they never run from her |
| Spell 1 | **Frostline** — a dash that cuts through what it passes and leaves them slowed | **The Long Look** — sets down a lens. What it sees can't move | **Ice Bloom** — a wall of crystal | **Wolf Call** — the Wolf Spirit fights beside you |
| Spell 2 | **White Veil** — a snow cloud that hides whoever stands in it | **Echo Double** — a copy of you that they hunt instead | **Thunderhead** — a ground slam that throws everything back | **Updraft** — a column of rising air anyone can ride |

| | **Edda**, bell-ringer | **Tor**, trapper |
|---|---|---|
| Plays like | cleric | rogue / hunter |
| M / G / W / S | +1 / 0 / +1 / +4 | +2 / +3 / +1 / 0 |
| Health | 105 | 95 |
| Weapons | bell mace and shield, frost staff | crossbow, short bow |
| Moves | nobody near her tires as fast; helps people up in half the time | climbs, lands without a sound |
| Notices | what is listening: hears Still Ones through walls | snares, weak ice, old paths |
| Spell 1 | **Hearth** — a circle of warmth that mends | **Snare** — a wire that holds the first thing that crosses it |
| Spell 2 | **Clear Bell** — breaks every hold and wind-up around her | **Hawk's Eye** — marks one enemy; everybody hits it harder |

Why these: the Still Ones can't move while watched, so each kit answers that differently. Eli makes more eyes. Boden stops needing them. Kira
isn't there. Silva brings help that never blinks.

Nothing in the case needs a particular person. Every lock has a second way in, and a lone player can finish as anyone.

## 5. Weapons

Two carried at a time; found ones are swapped at a cache. Arrows, bolts and spells are real things in the air: they take time, drop, stick
in what they hit and push it. The shooter's own view decides what was hit, up to 250 ms back.

| Weapon | Feel | Numbers |
|---|---|---|
| Gust launcher | fast, short, shoves | 16 a shot, 14 shots, strong push |
| Long rifle | one clean shot | 65, head ×1.6, 5 shots, no drop |
| Short bow | hold to draw, let go | 18–62 by draw, 26–60 m/s, drops |
| Crossbow | slow, heavy, goes through | 95, 78 m/s, pierces one, staggers |
| Frost staff | tap for bolts, hold for an orb | 18 a bolt; orb 55 over 3.5 m; both slow |
| Axe and shield | three swings; aim raises the shield | 34/34/52; blocks the front half; a late block throws a lance back |

Every hit does something you can see: chips and dust from stone, powder from snow, cracks across ice, a stagger, a limb thrown back, blood on the snow (`04c-dark-side.md`).

## 6. Enemies

They're people who were asked to stand still. They should look like it when they move. The Sentinel's body (`tools/art/listener`): a listener frozen where
it stood, jaw fallen open, chest forced apart round red ice, long torn ears, fingers that go on as icicles, stiff rags and a rust sash.

- **Sentinel.** Held by your eyes. Finds its way round buildings instead of into them. Works with others: one stands where you can see it
  while the rest go round. *Attacks:* a single heavy cut; a lunge from 6 m if you turn your back; when awake, a two-cut combination and a
  sidestep when you aim at it.
- **Warden.** Never hides. *Attacks:* a lance that leads a moving target; three lances in a fan; a slam that sends a ring of frost along the
  ground (jump it); a horn that wakes the others.
- **Drifter.** New. A torn cloak on the wind, only at night and in storms. Answers players who solve everything by flying. *Attacks:*
  circles above, dives, and drags a glider's speed away. Falls apart in rising air and in Thunderhead.
- **The First.** Boss, in three parts: it *listens* (it only knows where you are when you make noise), it *stands* (lances and rings, its
  court rises), it *remembers* (it uses your own spells). It can be stilled with three threads instead of killed.
- **The Gaunt.** What hunts the party (`server/caller.gd`, `docs/concept/gaunt/`). It can't be shot; it wants one of you alone. *How:* it stands far off
  where one person sees it, nearer each time they look. When they are 22 m from everybody else it lights a lantern only they can see and calls in a
  friend's voice. Whoever goes there alone, or stays alone, it comes for: slowly over backwards, down on its hands (1.8 s), then faster than a run and
  slower than a sprint. *What sends it off:* a friend within 11 m, a hearth, a clear bell, thunder, the White Veil, eight seconds of getting away.
  *Being taken:* you wake in a ring of ice, still playing, with three signs before you. Outside stand six stones; the others touch those three in your
  order. A hearth thaws the ring too, and blows break it from either side, loudly, in about half a minute whatever strikes it. Playing alone it only strikes (34). Not in the first four minutes, nor
  during the last stand.

Fairness: every attack has a wind-up of at least 0.6 s with its own sound; no more than two strike at one person at a time; difficulty follows
the number of players (section 3).

## 7. Exploring

- **The valley** (400 m) is hand-made and the case lives there. **The country beyond the rim** (1.4 km) grows anew every game: camps, stone
  circles, arches, lone houses, herds, and processions that move when you look away.
- **Caches.** Old chests at ruins and camps. No dice: each is shut in one of four ways, and the party works out how to open it. *Frozen*:
  five seconds of warmth beside it (a burning lantern, Freya's hearth), or blows. *Locked*: Kira's fingers, or blows. *Runes*: Echo Sight
  close by, a clear bell, or Eli. *Humming*: two people touching it together, anything cold, or Silva. Anybody can force any of them in seven
  seconds (Boden in three; two at it take half as long), which is loud, and forcing one that hums calls the nearest of them. Opened quietly,
  a chest offers two things; opened loudly, one.
- **Relics**, three carried, each changes how you play: *Owl feather* (sink less), *Ember heart* (mend while warm), *Rime ring* (cold lasts
  longer), *Wolf tooth* (more to what is staggered), *Moth lantern* (secrets glow), *Railway spike* (first shot after a dash), *Stone eye*
  (they stay frozen a moment after you look away), *Listener's bell* (hear them through walls).
- **Levels.** The party levels together, five times, at the story's turns. Each time you choose one of two boons for your person.
- **Side quests**, one from each suspect, so you learn who they are while you wonder if they did it: Runa's medicine sled, Soren's forty
  drums, Ivar's old dog, and the spare key Mira would rather you didn't look for.
- **Finding your way** without a minimap: smoke, light, birds, tracks, the ribbon fox, rising air.

## 8. Look and sound

- *Snow is a surface, not a colour*: wind-cut ridges, sparkle that moves with you, blue in the hollows, your own track behind you.
- *The air is visible*: cloud shadows crossing the valley, low mist in the hollows at dusk and dawn, spindrift off ridges and roofs, shafts of
  light through the wood, breath.
- *Sharper*: resolution follows what the device can really do, with finer shadows on strong ones.
- *Sound has places*: the wood creaks, the lake booms, the hamlet's fires crackle, ravens before an ambush and silence during one. Music
  only for dread, wonder and the hall.

## 9. Physics

Loose things are loose: barrels, crates and logs roll, fall and can be thrown at Still Ones by a gust. Snow drops from a shaken tree. Still
Ones break into pieces that tumble. Player movement gains slope, momentum and mantling; flight banks into turns and never snaps.

The server simulates anything that can hurt or block. Pieces, chips, powder and cloth are the client's own.

## 10. Build order and proof

| Step | What | Proof |
|---|---|---|
| **A. Feel** | flight, movement, four people, six weapons, enemy minds, loose props, look, ambience | unit tests for each rule; the playthrough bot finishes as each person; 0 script errors; iPad and iPhone frame times |
| **B. Adventure** | caches and rolls, relics, levels, side quests, Drifter | a bot that opens and swaps; the net test proves clients can't roll for themselves |
| **C. Campaign** | six seats, Orm, campaign save, mission 2 on the grown map, Edda and Tor | six-client net test; a campaign survives closing the app |
| **D. New maps** | The Long Line, The Drowned Street, then The Hall with the First and the five endings | playthroughs of every mission and to every ending |

What could go wrong: too much at once on a phone screen (each step adds no more than one touch button); a kit that trivialises the case
(the case never checks who you are); fights that drown the quiet (packs only after the relay wakes).
