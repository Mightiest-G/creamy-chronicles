#!/bin/bash
cd /workspace/project2/cast300k
for s in intact damaged underwear nude; do
  rm -rf luna/preview/blender_r3/$s
  BLEND=$PWD/luna/work/r3/luna_${s}_fin.blend OUTDIR=$PWD/luna/preview/blender_r3/$s POSES=rest,idle,walk,aim RES=560 CAPS=6 timeout 1200 /workspace/tools/blender-4.2.3-linux-x64/blender -b --python scripts/luna_render2.py > logs/render_r3_$s.out 2>&1
  echo "RENDERED $s $(ls luna/preview/blender_r3/$s | wc -l) $(date +%H:%M:%S)"
done
echo RENDER_R3_DONE
