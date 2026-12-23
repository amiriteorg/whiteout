# WHITEOUT expedition party

Standalone unarmed editions of Kira, Eli, Boden and Silva. The models use the project's original player patterns, hair, skinning, garments and motion solvers. The supplied four-player turnaround and Boden detail guided the sculpts and colours. No external model geometry or textures are included.

## Proportions

The supplied sheet gives each figure its own frame. These are working design dimensions for the group, measured in the straight bind pose from the soles to the highest point of hair or hat. The relaxed idle bends the legs slightly. Shoulder span measures the distance between upper arm pivots, inside the coat.

| Character | Dressed height | Shoulder span | Silhouette |
| --- | ---: | ---: | --- |
| Kira | 1.48 m | 0.256 m | Short legs, round cheeks, large knit cap |
| Eli | 1.74 m | 0.343 m | Athletic shoulders, tapered waist, split coat |
| Silva | 1.89 m | 0.273 m | Long legs, fitted waist, narrow sleeves |
| Boden | 2.05 m | 0.549 m | Broad chest, heavy arms, wide work boots |

The standalone field coats in patterns.py adapt WHITEOUT’s own player patterns from revision 249a889. The fit in people.py moves each joint and refits the garment, hair and equipment before the motion solver runs. Keep instance scale at one to preserve the height differences and designed ground speeds.

## Reviewing the cast

The package includes a shared-scale lineup and four views of each model. Study, Profile and Rear show the previous model, the supplied art and the revision at equal display height. Use those sheets to compare shapes within one character. Use Lineup to judge relative size across the party. Reference crops are confined to the review sheets.

Silva wears her braid over one shoulder in every view. The drawing places it over her shoulder in front and down the centre of her back in profile. The rig uses one continuous braid. Eli’s cross-body strap runs towards the hip carrying his map case.

Inspect the coats at rest and at full extension. The standing clips damp the hem movement so the pouches hang level. The running clips retain knee clearance and secondary motion. The export check also rejects leg weights pulling a trouser fold across the centre line in the bind pose.

The JSON vertex count measures the mesh before UV projection. The GLB duplicates corners shared by faces with different projection axes. Use the GLB position count when budgeting GPU memory. The editable Blender meshes weld coincident vertices with matching weights.

## In Godot

Import each GLB at 60 fps. The files are in metres, with +Y up, +Z forward and a stationary root at the origin. Use the vertex colours and the projected bind-pose UVs. The JSON alongside each model lists the playback speed in metres per second, duration and loop flag for each clip. Set the animation loop mode to linear for the listed loops. glTF does not encode the player’s loop setting.

| Movement | Metres per second |
| --- | ---: |
| Walk | 2.8 |
| Run | 4.7 |
| Sprint | 6.5 |
| Backwards and lateral steps | 2.6 |

Drive travel from the character controller and scale playback by actual speed divided by authored speed. Match left-foot contact at time zero across the forward gaits and right-foot contact halfway through each cycle. For a jump, let the controller supply vertical travel and switch from jump to fall and then land or land_hard.

All four rigs have 42 joints including the two hand sockets and the back socket. The poses assume empty hands. Use a separate upper-body layer for an equipped weapon. Motion is baked into the deform skeleton, including hair, coat and gear movement. The GLBs contain a 16-clip selection. The live game has additional action and equipment requirements, so these files stay in the standalone library.

## Editing and rebuilding

Open a Blender file and press Play for the run loop. All actions are retained in the Action Editor. Change the timeline range when selecting a different action. The Blender files add a Paint UV set alongside BindProjection and preserve vertex colours at face corners.

Run from the WHITEOUT checkout with Blender 5.2 and Godot 4.8 available.

```sh
blender -b --python-exit-code 1 -P tools/art/collection/build.py -- kira eli boden silva
tools/godot.sh --headless --script "$PWD/tools/art/collection/check.gd" -- "$PWD/assets/people"
blender -b --python-exit-code 1 -P tools/art/collection/editable.py -- kira eli boden silva
```

The build writes GLB and JSON pairs in assets/people. The editable export writes Blender scenes under build/party/blender. Regeneration replaces the corresponding generated files, so save hand edits under separate names.
