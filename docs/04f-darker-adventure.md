# 04f · Darker, and an escape room (owner's direction, 23 December 2026)

> DND inspired not actually rolling a d20 dice.
>
> and more sinister story, blood gore, visceral, beauty, deep dark storytelling, and a escaperoom/murder mystery, with monsters/evil spirits that
> are trying to kill you/split you up/kill the campaign, whilst the team solves the puzzles, mysteries by exploring and working together, gameplay
> time 0.5-2 hour on one map, and ofc multiple stories/games, landscapes, always big and vast freeroam, and many ways to solve them.

This overrides 01, 04, 04c and 09 where they differ. What it changes:

1. **No dice, anywhere.** What a tabletop game gives you is people with different talents, a world that answers, and more than one way to do a
   thing. A person's trait (Might, Grace, Wits, Spirit) opens a way that is theirs, quietly. Everybody else has at least two others.
2. **Every lock has three ways**: the way it was meant to be opened (found by looking), somebody's talent, and force. Force always works and is always heard.
3. **Something hunts the party**, not single players: it wants them apart. It is never just another enemy to shoot.
4. **The campaign can be lost.** Seven flames in the lodge. What costs one, and what lights one again, is told plainly.
   Built (`server/seven.gd`, `client/flames.gd`): seven lanterns along the lodge's porch. Somebody left lying until the cold has them costs one; so does
   leaving somebody in the Gaunt's ring for two and a half minutes. A sealed chest lights one, and so does freeing a friend by the signs. The seventh ends
   the night for everybody at once, so nobody waits; the last page says what put them out and nothing about the case.
5. **Nobody sits out.** Whoever is taken goes on playing where they were taken to, and the way out needs both sides.
6. **30 minutes for a party that goes straight for it, two hours for one that looks into everything.**
7. **Blood and what was done are shown**, in the low-poly manner of `04c-dark-side.md`: stylised, never a realistic body, and it can be turned off.
8. **Each map is its own story**, vast and free to roam in any order.

9. **The night has more than one end.** Built (`server/first.gd`, `npc/listener.gd`, `client/ritual.gd`, `client/titan.gd`): the First has stood on the lake
   from the start, and faces somewhere else each time the story moves on and nobody is looking. Once a name has been said the party chooses: over the
   pass, or down to the five bell stones round it. It is blind and goes for whatever is loudest, so some have to be loud far off while others stand quietly by a stone;
   three threads at once and it kneels for a minute. All stand still beside it and the valley sleeps; one of them takes its place; or they break it, and
   everything it kept quiet wakes. Orm says what it is, and how he knows.

10. **Light has a price.** Built (`npc/drifter.gd`): Drifters come out of the dark for whoever carries a burning lantern under the open sky. One circles, cries for a
    second and falls; it takes the light for a while and throws its bearer away from their friends. Put the light out in time, step aside, shoot it, or stand
    under a roof, by a hearth or at the lodge. One for a party of two, two for three or four, three for five.
11. **Wounds.** Built (`server/wounds.gd`): a blow that leaves less than 35 % opens a wound. It mends only halfway and leaves drops in the snow, and a Still One with
    nobody in sight goes from drop to drop. Standing still for five seconds binds it, less than two with a friend beside, and warmth closes it.

## What comes first (owner, the same night)

> but none of it matters if we can get the characters looking right, the objects, animals, vegetation, physics, ambience. all of that matters
> immensely. and needs to worked out and live up to or be better than the reference. we are going for low/medium poly cute characters(the main
> ones/user playable), and more marcab gorey sinister enemy creatures.

So the order is: looks before systems.

- **The four you play are cute**: soft low/medium poly (8–12 k triangles), big friendly eyes, clear colours, small round shapes, charm in how they stand and run.
- **What hunts them is macabre**: gaunt, wrong in proportion, bone, antler, frozen flesh and torn cloth, wounds that are cut planes of crimson and ice.
  The contrast between the two is the style of the game.
- Objects, animals, plants, physics and ambience are held against `docs/concept/` one by one, side by side, and aren't done before they match or beat it.

### How things sit on a person (owner, the same night)

> and running should have the people lean their. body a little forward like real running would, elements, weapons, jackets, etc should physically
> makes sense and be attached, swords and bows etc on the back could use a satisfying magnet mechanic, and other smart solutions so things make sense.

- A run is a fall that is caught: 24 to 30 degrees from hip to neck at a sprint, nothing at a walk, the head level (`Avatar.FALLING`, `CARRIAGE`).
- There is a steel catch on every pack (`game/scripts/client/holster.gd`). The hand goes over the shoulder and lets go; the weapon is pulled in,
  faster the nearer it is, knocks once and rides there, swaying about the catch. Drawing is the same pull into the palm.
- Both weapons are always carried where one can see them, laid against the measured shape of the pack so that they touch it. The shield goes outermost.
- Nothing floats: whatever is worn ends in something that holds it. `tests/unit/holster.gd` checks the weapons.

### What one carries (owner, the same night)

> and maybe make sure that the backpacks they have on are used, and characters shouldnt have a ridiculous amount of weapons on their back, their
> primary and a sidearm/and their special magical ability, erverything else "goes in the rucksack"

- One weapon on the back, one small one at the right hip (`small` in `Weapon.KINDS`), two spells. Nothing else is worn on the outside.
- Relics and evidence go into the rucksack where everybody can see it (`Avatar.put_away`), and the notebook is now the rucksack: what is worn on top,
  three pockets for relics, then what we know.

### What hunts them: the Gaunt (owner, 23 December, with two sheets: `docs/concept/gaunt/`)

> Super eerie monster enemy … moving and articulating its joints in the most disturbing unnatural ways possible
>
> Creature moving almost too quick/random

- Black, faceless, one joint too many in each leg, hands that reach the ground. 3.9 m at full stretch, 7,000 triangles, 60 bones (`tools/art/gaunt/build.py`).
- It has no clips. `game/scripts/client/gaunt.gd` works the body out: ten poses from the sheet, hands and feet that hold the real ground,
  joints that fold either way. `tools/capture/gaunt.gd` photographs the poses like the sheet and films it.
- **Slow and deliberate, never twitching.** The head turns first, in small audible clicks, then the neck, then the rest in one slow pull. Then nothing at
  all for a while. One joint at a time goes wrong, stays wrong, and is wound back. It runs in long even strides, now and then on its back.
- Less motion in the settings: no clicks and nothing goes wrong, it only changes how it stands.
