#!/bin/bash
# The review images of the adventure's people, weapons and clips: docs/captures/adventure/people-*.jpg, taken from the shipped GLBs.
#   capture/adventure.sh [weapons,upper,moves,orm,lantern,edda,tor,wings]   what to redo; everything when nothing is named
set -e
cd "$(dirname "$0")/.."
R=$(cd ../../.. && pwd); M=$R/game/assets/models; O=$R/docs/captures/adventure; T=$(mktemp -d)
WHAT=",${1:-weapons,upper,moves,orm,lantern,edda,tor,wings},"
P4=scout,tracker,courier,ranger
on() { [[ "$WHAT" == *",$1,"* ]]; }
shoot() { python3 capture/shots.py "$M" "$@" | grep -v "^shot" || true; }
jpg() { magick "$1" -resize "$2x>" -strip -interlace JPEG -quality 86 -define jpeg:extent=390kb "$O/people-$3.jpg"; }
mkdir -p "$O"
if on weapons; then
  shoot "$T" arms x
  magick \( "$T"/arm_{short_bow,crossbow}.png +append \) \( "$T"/arm_{frost_staff,axe}.png +append \) \( "$T"/arm_{shield,bell_mace}.png +append \) \( "$T"/arm_{arrow,bolt}.png +append \) -append "$T/a.png"; jpg "$T/a.png" 2000 weapons
  magick "$T"/arm_{chest,d20}.png -append "$T/a.png"; jpg "$T/a.png" 1500 chest-and-d20
  shoot "$T" "hold:bow_draw@0+bow_aim@0+crossbow_aim@0+staff_aim@0+staff_charge@0+axe_ready@0+shield_up@0:q" $P4
  magick "$T"/hold_{scout,tracker,courier,ranger}_q.png -append "$T/a.png"; jpg "$T/a.png" 2000 weapons-in-hand
fi
if on upper; then     # each weapon on another person, from behind and from the front
  i=0
  for s in "tracker bow_draw+bow_aim+bow_loose bow" "scout crossbow_aim+crossbow_fire+crossbow_reload crossbow" "ranger staff_aim+staff_bolt+staff_charge+staff_orb staff" "courier axe_ready+axe_a+axe_b+axe_c axe" "courier shield_up+shield_hit+shield_parry shield"; do
    set -- $s
    shoot "$T" "rows:$2:q:b,rows:$2:fq:f" $1
    magick "$T/$1_b.png" "$T/$1_f.png" -append "$T/a.png"; jpg "$T/a.png" 1500 clips-$3
  done
fi
if on moves; then     # the whole body, and the four ways to steer the glider
  shoot "$T" "rows:slam+call+plant:side:a,rows:slam+call+plant:fq:b" courier
  magick "$T"/courier_{a,b}.png -append "$T/a.png"; jpg "$T/a.png" 1500 clips-slam-call-plant
  shoot "$T" "rows:mantle+stagger+open:side:a,rows:mantle+stagger+open:q:b" scout
  magick "$T"/scout_{a,b}.png -append "$T/a.png"; jpg "$T/a.png" 1500 clips-mantle-stagger-open
  shoot "$T" "rows:glide+glide_l+glide_r+glide_dive+glide_flare:side:a,rows:glide+glide_l+glide_r+glide_dive+glide_flare:back:b" tracker
  magick "$T"/tracker_{a,b}.png +append "$T/a.png"; jpg "$T/a.png" 2000 clips-flight
fi
turn() {              # front, three quarters, back and face
  shoot "$T" close,face $1; magick "$T"/close_$1_{f,q,b}.png "$T"/face_$1_q.png -resize x900 +append "$T/a.png"; jpg "$T/a.png" 2000 $1
}
if on orm; then
  turn orm
  shoot "$T" "rows:lean+point+lift_lamp+laugh+sit_fire:side:a,rows:lean+point+lift_lamp+laugh+sit_fire:fq:b,rows:idle+walk+run+talk+talk_b+downed:fq:c" orm
  magick "$T"/orm_{a,b}.png +append "$T/a.png"; jpg "$T/a.png" 2000 clips-orm
  jpg "$T/orm_c.png" 1500 clips-orm-common
  shoot "$T" "arms,zoom:idle@0:20:-.42/1.72/.24:.62" orm; magick "$T/arm_lamp_staff.png" \( "$T/zoom_orm.png" -resize x420 \) +append "$T/a.png"; jpg "$T/a.png" 1900 lamp-staff
fi
if on lantern; then
  shoot "$T" "lantern,rows:lantern:back:a,rows:lantern:fq:b" tracker
  shoot "$T" "hold:lantern@0:back,hold:lantern@0:fq" $P4
  magick \( "$T"/hold_{scout,tracker,courier,ranger}_back.png +append \) \( "$T"/hold_{scout,tracker,courier,ranger}_fq.png +append \) -append "$T/h.png"
  magick "$T"/tracker_{a,b}.png -append "$T/c.png"
  magick "$T/lantern.png" "$T/h.png" "$T/c.png" -resize 1500x -append "$T/a.png"; jpg "$T/a.png" 1500 lantern
fi
for n in edda tor; do if on $n; then       # and a few of the clips the game shows most, on their own cloth
  turn $n
  shoot "$T" "rows:idle+walk+run+roll+bow_loose+axe_c:q:a,rows:slam+plant+mantle+glide+hit+lantern:q:b" $n
  magick "$T/$n"_{a,b}.png +append "$T/a.png"; jpg "$T/a.png" 2000 clips-$n
fi; done
if on wings; then
  SETS=wings,wings_crystal,wings_owl,wings_raven,wings_moth,wings_aurora
  shoot "$T" wings:tracker,wingclips:tracker $SETS
  magick \( "$T"/set_wings{,_crystal}.png +append \) \( "$T"/set_wings_{owl,raven}.png +append \) \( "$T"/set_wings_{moth,aurora}.png +append \) -append "$T/a.png"; jpg "$T/a.png" 2000 wings
  magick \( "$T"/frames_wings{,_crystal}.png +append \) \( "$T"/frames_wings_{owl,raven}.png +append \) \( "$T"/frames_wings_{moth,aurora}.png +append \) -append "$T/a.png"; jpg "$T/a.png" 2000 clips-wings
fi
rm -rf "$T"
