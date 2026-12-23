#!/bin/bash
# round 3 pipeline reruns (one Blender at a time, sequential). blends -> luna/work/r3/
cd /workspace/project2/cast300k; mkdir -p luna/work/r3
BL=/workspace/tools/blender-4.2.3-linux-x64/blender
COMMON="DW=1.0 SHZ=0.07 WMODE=heat ARMAX=1.6 LOOSEMAX=3000 SMIT=24"
for S in ${STATES:-intact damaged underwear nude}; do
  EX=""
  [ "$S" != intact ] && EX="RSMOOTH=20"
  [ "$S" = damaged ] && EX="$EX TRIM=-0.5,-0.265,-0.05,0.12,0.56,0.64"
  env $COMMON $EX STATE=$S OUTBLEND=$PWD/luna/work/r3/luna_$S.blend timeout 1500 $BL -b --python scripts/luna_pipe.py > logs/pipe_${S}_r3.out 2>&1
  BLEND=$PWD/luna/work/r3/luna_$S.blend TAG=${S}_r3 timeout 900 $BL -b --python scripts/luna_post.py > logs/post_${S}_r3.out 2>&1
  echo "== $S $(date +%H:%M)"; grep -o "loose parts.*\|trim:.*\|heat weights.*\|Traceback.*\|Error.*" logs/pipe_${S}_r3.out | cut -c1-200; grep GATE logs/post_${S}_r3.out | cut -c1-70
done
echo R3_DONE
