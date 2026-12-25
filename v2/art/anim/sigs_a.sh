#!/bin/zsh
# The added clips of Volt, Ronin and Halo (sigs_a.py), solved, dressed with the robot's moving parts, cooked and put into
# the finished packs. Nothing else in the packs changes.      art/anim/sigs_a.sh WORK [volt ronin halo]
set -e
R=${0:A:h:h:h}; W=${1:A}; shift; [[ $# == 0 ]] && set -- volt ronin halo
E=$R/engine; P=$E/assets/fighters/clips; mkdir -p $W/out; export KB_ANIM_WORK=$W KB_ANIM_DIR=$W/anim KB_ROBOTS=$R/art/robots KB_RULES=$E/src/gen/rules.h
cp $R/art/anim/sigs_a.py $W/anim/          # WORK/anim: copy of art/anim with the rigs of the finished models (art/anim/tools/dump_glb.py)
for b in $@; do (
  export KB_BODY=$b; cd $W/anim; o=$W/out/$b
  case $b in
    volt) n=(sig_finale sig_finale_R); python3 sigs_a.py $o.glb;;
    ronin) n=(sig_turned); python3 sigs_a.py $o.raw.glb; python3 $R/art/robots/ronin/layer.py $W/anim $R/art/robots/ronin/export/ronin.glb $R/art/robots/ronin/export/ronin.json $o.raw.glb $o.glb;;
    halo) n=(sig_encore sig_encore_land); python3 sigs_a.py $o.raw.glb; python3 $R/art/robots/halo/wingclips.py $W/anim $R/art/robots/halo/export/halo.glb $R/art/robots/halo/export/halo.json $o.raw.glb $o.glb;;
  esac
  [[ -f $o.raw.json ]] && cp $o.raw.json $o.json
  pack=$P/$b.kba; [[ $b == volt ]] && pack=$P/shared.kba
  $E/build/clipcook $o.kba $o.glb $o.json; $E/build/clipedit $pack $o.new.kba "+"${^n}=$o.kba; cp $o.new.kba $pack
) & done
wait
