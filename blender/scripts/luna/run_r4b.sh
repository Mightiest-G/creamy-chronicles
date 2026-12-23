#!/bin/bash
cd /workspace/project2/cast300k; BL=/workspace/tools/blender-4.2.3-linux-x64/blender; W=$PWD/luna/work
C="CARRY_CLIPS=walk CARRY_PITCH=-8 GROUND=1 RIFLE_MAT=1 REANCHOR=1"
SH="SHOULDER=1 SH_MODE=rigidflank SH_CAPS=1 SH_R=0.14 SH_IT=10"
env $C SOLE_FIX=1 BLEND=$W/r3/luna_damaged_fin.blend OUTBLEND=$W/r4/luna_damaged_r4.blend STATE=damaged TAG=damaged_r4 timeout 1200 $BL -b --python scripts/luna_r4.py > logs/r4_damaged.out 2>&1
env $C $SH BLEND=$W/r3/luna_underwear_fin.blend OUTBLEND=$W/r4/luna_underwear_r4.blend STATE=underwear TAG=underwear_r4 timeout 1200 $BL -b --python scripts/luna_r4.py > logs/r4_underwear.out 2>&1
env $C $SH TEXDIR=/tmp/r4_nudetex BLEND=$W/r3/luna_nude_fin.blend OUTBLEND=$W/r4/luna_nude_r4.blend STATE=nude TAG=nude_r4 timeout 1200 $BL -b --python scripts/luna_r4.py > logs/r4_nude.out 2>&1
for S in intact damaged underwear nude; do
  grep -o "Traceback.*\|Error.*\|AssertionError.*" logs/r4_$S.out | head -2
  BLEND=$W/r4/luna_${S}_r4.blend TAG=${S}_r4 OUTGLB=$PWD/luna/export/r4/raw_char_luna_${S}_test.glb timeout 900 $BL -b --python scripts/luna_post.py > logs/post_${S}_r4.out 2>&1
  echo "== $S $(date +%H:%M)"; grep "GATE\|EXPORTED\|Traceback" logs/post_${S}_r4.out | cut -c1-75
done
echo R4B_DONE
