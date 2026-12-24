# The interface

The owner's fourth brief, 22 December 2026. Sheets in `docs/concept/`: `ui-hud`, `ui-map`, `ui-dialogue`, `ui-settings`, `ui-lobby`, `ui-components`.

> The interface should feel like an extension of the world: cinematic, minimal, mysterious and exceptionally readable on a phone. [...] The landscape
> remains the main attraction. No cluttered RPG interface, oversized minimap or permanent inventory panels.

## Identity
| Ivory `#F3E9D7` | Slate `#2C3A46` | Glacier `#A9C4D6` | Amber `#D4A25C` | Crimson `#8B2E2E` |
|---|---|---|---|---|
| words, meters | panels, 60–80 % opaque | teammates, breath, magic | objective, choice in focus | health, danger, blood setting |

Headings in a serif (Cormorant Garamond), everything read while playing in a sans (Inter). Icons are our own: geometric, one colour, thin line. Panels are translucent
slate with a hairline border and a diamond where something is chosen. Things fade; nothing slides or bounces.

## What is on screen, and when
| Doing | On screen |
|---|---|
| Exploring | compass strip at the top, objective (steps back to a small line after 9 s, and stays), party portraits top left |
| Fighting | crosshair, health, breath, ammunition, spells with radial cooldowns |
| Flying | height above ground, breath, heading and rising air on the compass |
| Investigating | one prompt at the thing itself, a clue mark on the compass while Echo Sight lasts |
| Talking | speaker, words, up to four answers, history |
| In danger | crimson vignette, a mark on the ring round the crosshair pointing at what is about to hit |
| Down | who is near, how long, and a view of the others while you wait. Nobody is out for the rest of a session |
| Cutscene | subtitles |

A full map (`ui-map`) opens on its own: painted from the real landscape, fog over what nobody has seen, names as places are found, one waypoint each, shared
with the party. The small round map on two of the sheets is **off by default** and can be turned on; the compass, smoke, light and birds come first.

## Talking to each other
- Pings: *danger*, *look here*, *gather here*. One button, held for the choice; they show in the world, on the compass and on the map.
- Text: everybody, or one person. The host passes private lines only to the two concerned. Length and rate are limited.
- Voice: nearer is louder. Off until someone turns it on; then the microphone is asked for once. Muting anyone is one tap.
- History of dialogue and the notebook hold everything that was said and found.

## Settings
Controls, graphics, audio, accessibility: subtitle size 80–150 %, speaker names, HUD scale 80–130 %, HUD opacity, high contrast, less motion, camera shake,
blood full / less / none, voice, text, round map, left-handed layout. English and Danish.

## Rules that stay
- **Four players in a session for now** (the host and the files allow six later). Player counts, roles and names on the sheets are illustrations.
- The lobby shows who somebody plays and whether they are ready. A secret role never appears in a lobby, a roster, a snapshot or a log.
- 44 pt touch targets, 4.5:1 text contrast over snow and at night, nothing important told by colour alone.

## Order
HUD and components, then prompts/dialogue, settings and Danish, map, lobby with text and pings, voice last (it needs a microphone permission and its own privacy text).
