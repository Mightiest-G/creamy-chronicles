#!/bin/bash
cd /workspace/project2/cast300k; BL=/workspace/tools/blender-4.2.3-linux-x64/blender; W=$PWD/luna/work
for S in intact damaged; do
  BLEND=$W/r3/luna_${S}_fin.blend OUTBLEND=$W/r4/luna_${S}_r4.blend STATE=$S TAG=${S}_r4 CARRY_PITCH=-32 timeout 900 $BL -b --python scripts/luna_r4.py > logs/r4_${S}.out 2>&1
done
BLEND=$W/r3/luna_nude_fin.blend OUTBLEND=$W/r4/luna_nude_r4.blend STATE=nude TAG=nude_r4 CARRY_PITCH=-32 SHOULDER=1 SH_MODE=rigidflank SH_CAPS=1 SH_R=0.14 SH_IT=10 TEXDIR=/tmp/r4_nudetex timeout 900 $BL -b --python scripts/luna_r4.py > logs/r4_nude.out 2>&1
cp $W/r4/luna_underwear_t1.blend $W/r4/luna_underwear_r4.blend
for S in intact damaged underwear nude; do
  BLEND=$W/r4/luna_${S}_r4.blend TAG=${S}_r4 OUTGLB=$PWD/luna/export/r4/raw_char_luna_${S}_test.glb timeout 900 $BL -b --python scripts/luna_post.py > logs/post_${S}_r4.out 2>&1
  echo "== $S $(date +%H:%M)"; grep "GATE\|EXPORTED\|Traceback" logs/post_${S}_r4.out | cut -c1-75
done
echo R4_DONE
