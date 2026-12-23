# WHITEOUT — Gameplay art direction

The owner's brief of 23 December 2026. It overrides 04 to 04d wherever they differ, and it is the quality target for every picture the game makes.

> A world so beautiful you almost forget something is terribly wrong.
>
> The aesthetic combines sculpted low-poly geometry, painterly colors, atmospheric lighting and expressive character movement. These are visual development concepts rather than actual engine screenshots, designed to establish the quality target for your development agents.
>
> Beautiful by nature. Sinister by design.

## The six places

| Concept | In the owner's words | What it asks of the game |
|---|---|---|
| [The Cloudwhale Valley](concept/play-cloudwhale-valley.jpg) | immense landscapes, flying creatures and multiplayer gliding | A whale the size of a mountain among the clouds; three gliders over a river valley; a broken armillary on an arch-pierced cliff; cloud banks lying below the player |
| [The Golden Woods](concept/play-golden-woods.jpg) | sunlit birch forests, magical wildlife and ancient ruins | Birches still in golden leaf, low sun through an overgrown viaduct, lantern moths, a light fox, open water with floes |
| [The Silent Village](concept/play-silent-village.jpg) | bloody footprints, warm cabins and sinister entities | Crimson prints leading to a lit lodge, lantern light on snow, the last sun on the peaks, an antlered shape in the fog |
| [The Frozen Crossing](concept/play-frozen-crossing.jpg) | high-speed reindeer riding across reflective ice | Ice that mirrors sky, peaks and falls; emerald light in the cracks; spray from the hooves |
| [The Serpent's Sanctuary](concept/play-serpents-sanctuary.jpg) | subterranean glaciers and mysterious puzzles | A cave of glowing crystal, one shaft of daylight, a sleeping serpent round a sealed door between two statues |
| [The Long Night](concept/play-long-night.jpg) | moonlight, auroras and supernatural encounters | Emerald aurora over and in the water, a large moon, white owls, small warm lights far below |

## Catalogues

Front, left, back and right of each thing: [wings and gliders](concept/cat-wings.jpg), [magic and mid-range](concept/cat-magic.jpg), [melee](concept/cat-melee.jpg), [ranged](concept/cat-ranged.jpg), [relics](concept/cat-relics.jpg), [wolf spirit and lantern moth](concept/cat-wolf-moth.jpg), [cloud whale and cranes](concept/cat-sky-creatures.jpg), [Branchwalker, Stone Guardian, Glacier Serpent](concept/cat-entities.jpg), [tortoise, moss hare, ice ibex](concept/cat-spirits.jpg). They are design intent, not meshes to copy: everything stays our own work.

## What all six share

1. **Snow is sculpted.** Broad flat planes with crisp edges, soft lips over dark rock, two values: warm cream-rose in the sun, violet-blue in the shade. Prints are cut deep into it.
2. **Rock is broken into tall dark columns** with thick snow caps, in the first ten metres as well as on the horizon.
3. **Peaks are huge, sharp and lit at the tips** while the valley is already in shade.
4. **Ice and water mirror** the sky, the falls and the lamps, and glow emerald from within.
5. **One warm light against the cold**: a low sun, a lantern on the pack or in the hand, a window.
6. **The person fills a third of the height of the frame**, seen from behind: big pack with a bedroll and a lantern, wide coat with a pale zigzag hem split into pointed tails, long torn scarf streaming, pale loose hair and braids, fur cuffs, wrapped boots. The silhouette moves.
7. **Something large and quiet is always there**, a whale, a serpent, antlers in the fog, and nobody remarks on it.

## Turnaround sheets (added 23 December 2026)

The owner supplied flat-on drawings of 25 subjects from four sides: `docs/concept/turnaround-*.jpg`. **For the shape, proportion, clothing and colour of anything on them they come before every other picture.** The mood pictures still decide light and setting.

- `turnaround-expedition.jpg` Kira (scout), Eli (tracker), Boden (courier), Silva (ranger)
- `turnaround-villagers.jpg` weather observer (Ivar), ranger, lodge keeper (Søren), traveler, courier
- `turnaround-wayfarer.jpg` the Wayfarer (Orm) and the staff
- `turnaround-beasts-small.jpg` arctic fox, snowshoe hare, raven, ptarmigan
- `turnaround-beasts-large.jpg` snow leopard, stoat, snowy white owl, black wolf
- `turnaround-grazers.jpg` reindeer with and without antlers, musk ox
- `turnaround-spirits.jpg` sky manta, snow wisp, moonfeather owl

The owner's words about them: "Boden is a big tall lad, silva is tall and slim, eli medium athletic build, short and cute kira." "Pixel peep, perfectionist mindset." A model has to be as elegant as the drawing; the finish aimed for is a sculpt of about 10,000 triangles with closed, softly rounded forms, broad cloth folds and clean faces and hands.

`tools/art/likeness.py` draws a model from the sheet's four sides beside the drawing and measures the outlines. Aim for an overlap of 0.90 or more in every view, then look at the faces: the number finds wrong proportions, only the eye finds a wrong expression.
