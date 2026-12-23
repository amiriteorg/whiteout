# 04a · Art direction (owner's brief, 2026-12-22)

**Alpine impressionism meets psychological thriller.** This overrides `04-art-world.md` wherever the two differ
(palette, character line-up, sky). The sheets in `docs/concept/` are visual targets, not game captures and not assets.

The world should be beautiful enough that players stop moving to look at it. The sinister side comes from gameplay and
environmental storytelling, not horror imagery, and the world stays beautiful after the story turns dark.

## Permanent rules
1. Beauty through composition, not complexity.
2. Every object belongs to the same handcrafted world.
3. Sinister elements emerge from events, not from making the whole world dark and ugly.

## Palette
Porcelain `#E9EAF0` · Winter sun `#FFF1D8` · Glacier `#A8CBE7` · Blue shadow `#667FA5` · Spruce `#395A58` ·
Warm stone `#A78F78` · Ember `#B6503A` · Charcoal `#28333E`

## Look
- Geometry: simplified, sculpted low-poly. Materials: matte painted colour fields, minimal texture noise.
- Light: pink winter sun, deep blue shadows, soft haze. Drifting snow, empty landscape, distant wildlife, silence.
- Cel shading (owner, 2026-12-23): light comes in flat tones with a cut edge that only the brush frays, never a gradient; shade is blue, not violet: snow in shade is about (132, 150, 185) and open sky about (165, 175, 204), measured from the owner's pictures;
  lamplight falls off in three pools. All of it takes its tones from `game/assets/materials/cel.gdshaderinc`.
- Over that lies a pen line, violet and never black, where one thing ends in front of another (`contour.gdshader`). It thins with distance, haze covers it,
  and what is thinner than the pen, like grass, has none. The three lightest quality levels leave it out.
- Violence: stylised and abrupt against the calm.

## Three moods
- Open valley: luminous mountains, wide frozen water, views that invite exploring.
- Forest: intimate, quiet, long shadows, small clues.
- Abandoned settlements: warm lights and signs of life in a cold, deserted world.

## Player characters (recognisable from behind, at a distance)
| Id | Silhouette | Signature |
|---|---|---|
| `scout` | short, agile, asymmetrical | ivory coat, rust-red scarf |
| `tracker` | stocky, broad shoulders | teal fur-lined hood |
| `courier` | light, slender | ochre cape |
| `ranger` | tall, angular | deep navy overcoat |

One rig and one set of mechanics; different clothing, proportions and personality. No huge eyes, no Christmas elves, no
generic tactical soldiers. Charming, without making the darker story childish.
