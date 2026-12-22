#!/bin/bash
# Every review image in docs/captures/characters, taken from the shipped GLBs in a scratch Godot project.
set -e
cd "$(dirname "$0")/.."
R=$(cd ../../.. && pwd); M=$R/game/assets/models; O=$R/docs/captures/characters; T=$(mktemp -d)
P4=scout,tracker,courier,ranger
shoot() { python3 capture/shots.py "$M" "$@" | grep -v "^shot" || true; }
mkdir -p "$O"
shoot "$O" "lineup,behind" $P4
shoot "$O" "rows:idle+walk+run+sprint+jump+double_jump:q:sheet_move,rows:fall+land+glide+flap+dash+slide:q:sheet_air,rows:aim_idle+fire+reload+roll+strafe_l+walk_back:fq:sheet_fight" $P4
shoot "$O" "wild,gear" x
shoot "$T" "lineup" mira,ivar,runa,soren,aksel,sentinel,warden
mv "$T/lineup_front.png" "$O/cast_front.png"; mv "$T/lineup_back.png" "$O/cast_back.png"
shoot "$O" "rows:idle+walk+windup+strike+throw:fq:sheet" sentinel,warden
shoot "$O" "rows:idle+talk+talk_b+sit+walk:fq:sheet" mira,ivar,runa,soren
shoot "$O" "rows:dead:q:dead" aksel
shoot "$T" "wclip:walk:side,wclip:run:side" reindeer,fox,wolf,hare
shoot "$T" "wclip:hop:side,wclip:takeoff:side,wclip:fly:side" raven,eagle
shoot "$T" "face" $P4
magick "$T"/{reindeer,fox,wolf,hare}_walk_side.png "$T"/{reindeer,fox,wolf,hare}_run_side.png -append "$O/wildlife_gaits.png"
magick "$T"/{raven,eagle}_{hop,takeoff,fly}_side.png -append "$O/birds_sheet.png"
magick "$T"/face_{scout,tracker,courier,ranger}_f.png +append "$O/faces.png"
rm -rf "$T"
