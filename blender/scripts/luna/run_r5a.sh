#!/bin/bash
# r5 step A: rifle polish (aim/fire stock back+down, walk lift, run tilt) on the r4 blends, then post (gates) + raw export to export/r5
cd /workspace/project2/cast300k; BL=/workspace/tools/blender-4.2.3-linux-x64/blender; W=$PWD/luna/work
declare -A BASE=( [intact]="0.0,-0.06,0.07" [damaged]="-0.02,-0.06,0.07" [underwear]="0.0,-0.06,0.07" [nude]="0.03,-0.03,0.07" )
declare -A RUNP=( [intact]=5 [damaged]=9 [underwear]=13 [nude]="" )
for S in intact damaged underwear nude; do
  ROT=""; PIT=0; if [ -n "${RUNP[$S]}" ]; then ROT=run; PIT=${RUNP[$S]}; fi
  env REANCHOR=1 RE_BASE=${BASE[$S]} HEAD_CLEAR=0.015 CARRY_CLIPS=walk,run ROT_CLIPS=$ROT CARRY_PITCH=$PIT LIFT_CLIPS=walk BLEND=$W/r4/luna_${S}_r4.blend OUTBLEND=$W/r5/luna_${S}_r5a.blend STATE=$S TAG=${S}_r5a timeout 1500 $BL -b --python scripts/luna_r4.py > logs/r5a_$S.out 2>&1
  grep -o "Traceback.*\|Error.*\|AssertionError.*" logs/r5a_$S.out | head -2
  grep "reanchor \|lift " logs/r5a_$S.out | cut -c1-420
  BLEND=$W/r5/luna_${S}_r5a.blend TAG=${S}_r5a OUTGLB=$PWD/luna/export/r5/raw_char_luna_${S}_test.glb timeout 900 $BL -b --python scripts/luna_post.py > logs/post_${S}_r5a.out 2>&1
  echo "== $S $(date +%H:%M)"; grep "GATE\|EXPORTED\|Traceback" logs/post_${S}_r5a.out | cut -c1-90
done
echo R5A_DONE
