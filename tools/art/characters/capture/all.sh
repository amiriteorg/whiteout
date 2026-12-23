#!/bin/bash
# The review images in docs/captures/characters, taken from the shipped GLBs in a scratch Godot project.
#   capture/all.sh people   only the people and their glider
#   REVIEW=dir              also keep the full-size sheets of every clip there
set -e
cd "$(dirname "$0")/.."
R=$(cd ../../.. && pwd); M=$R/game/assets/models; O=$R/docs/captures/characters; T=$(mktemp -d); V=${REVIEW:-$T/review}
P4=scout,tracker,courier,ranger; S5=mira,ivar,runa,soren,aksel; HOST=sentinel,warden
shoot() { python3 capture/shots.py "$M" "$@" | grep -v "^shot" || true; }
jpg() { magick "$1" -resize "$2x>" -strip -interlace JPEG -quality 86 -define jpeg:extent=390kb "$O/$3.jpg"; }
two() { magick \( "$1" "$2" +append \) \( "$3" "$4" +append \) -append "$T/two.png"; }
mkdir -p "$O" "$V"
# the playable four: front, back, faces, and what they do in the wilds
shoot "$T" "lineup,face" $P4
jpg "$T/lineup_front.png" 1600 lineup_front; jpg "$T/lineup_back.png" 1600 lineup_back
shoot "$T" "rows:ride+ride_fast+mount+hang+cast+cast_hold+veil:q:new" $P4
two "$T"/{scout,tracker,courier,ranger}_new.png; jpg "$T/two.png" 2200 new_clips
# everyone else
shoot "$T" "lineup" $S5,$HOST
jpg "$T/lineup_front.png" 1800 cast_front; jpg "$T/lineup_back.png" 1800 cast_back
shoot "$T" "face" $S5
magick \( "$T"/face_{scout,tracker,courier,ranger}_f.png +append -resize 2000x \) \( "$T"/face_{mira,ivar,runa,soren,aksel}_f.png +append -resize 2000x \) -append "$T/faces.png"; jpg "$T/faces.png" 2000 faces
shoot "$T" "rows:talk+sit+walk+dead:fq:cast" mira,ivar,runa,soren
two "$T"/{mira,ivar,runa,soren}_cast.png; jpg "$T/two.png" 2200 cast_clips
if [ -n "$REVIEW" ]; then
  shoot "$V" "behind,rows:idle+walk+run+sprint+jump+double_jump:q:sheet_move,rows:fall+land+glide+flap+dash+slide:q:sheet_air,rows:aim_idle+fire+reload+roll+strafe_l+walk_back:fq:sheet_fight,grip,gear" $P4
  shoot "$V" "rows:idle+walk+windup+strike+throw+dead:fq:sheet" $HOST
  shoot "$V" "rows:idle+talk+talk_b+sit+walk+run+dead:q:sheet" $S5
fi
if [ "$1" != people ]; then
  shoot "$O" "wild" x
  shoot "$T" "wclip:walk:side,wclip:run:side" reindeer,fox,wolf,hare
  shoot "$T" "wclip:hop:side,wclip:takeoff:side,wclip:fly:side" raven,eagle
  magick "$T"/{reindeer,fox,wolf,hare}_walk_side.png "$T"/{reindeer,fox,wolf,hare}_run_side.png -append "$O/wildlife_gaits.png"
  magick "$T"/{raven,eagle}_{hop,takeoff,fly}_side.png -append "$O/birds_sheet.png"
fi
rm -rf "$T"
