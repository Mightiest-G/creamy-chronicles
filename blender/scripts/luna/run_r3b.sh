#!/bin/bash
# round 3b: intact/damaged pipeline rerun with SKINSHARD, then finish pass (rifle, seams, ground, support IK) + gates + export for all 4
cd /workspace/project2/cast300k; mkdir -p luna/work/r3 luna/export/r3
BL=/workspace/tools/blender-4.2.3-linux-x64/blender
COMMON="DW=1.0 SHZ=0.07 WMODE=heat ARMAX=1.6 LOOSEMAX=3000 SMIT=24"
for S in ${PIPE_STATES-intact damaged}; do
  EX="SKINSHARD=1"; [ "$S" != intact ] && EX="$EX RSMOOTH=20"
  env $COMMON $EX STATE=$S OUTBLEND=$PWD/luna/work/r3/luna_$S.blend timeout 1500 $BL -b --python scripts/luna_pipe.py > logs/pipe_${S}_r3b.out 2>&1
  echo "== pipe $S $(date +%H:%M)"; grep -o "skinshard:.*\|loose parts.*\|Traceback.*\|Error.*" logs/pipe_${S}_r3b.out | cut -c1-200
done
for S in ${FIN_STATES-intact damaged underwear nude}; do
  BLEND=$PWD/luna/work/r3/luna_$S.blend OUTBLEND=$PWD/luna/work/r3/luna_${S}_fin.blend STATE=$S timeout 900 $BL -b --python scripts/luna_finish.py > logs/finish_$S.out 2>&1
  grep -o "Traceback.*\|Error.*" logs/finish_$S.out | head -3
  BLEND=$PWD/luna/work/r3/luna_${S}_fin.blend TAG=${S}_r3 OUTGLB=$PWD/luna/export/r3/raw_char_luna_${S}_test.glb timeout 900 $BL -b --python scripts/luna_post.py > logs/post_${S}_r3.out 2>&1
  echo "== fin $S $(date +%H:%M)"; grep "GATE\|EXPORTED" logs/post_${S}_r3.out | cut -c1-80
done
echo R3B_DONE
