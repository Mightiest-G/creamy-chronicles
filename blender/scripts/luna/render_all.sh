#!/bin/bash
cd /workspace/project2/cast300k
for s in intact damaged underwear nude; do
  BLEND=$PWD/luna/work/luna_$s.blend OUTDIR=$PWD/luna/preview/blender/$s POSES=rest,idle,aim,walk RES=640 CAPS=6 /workspace/tools/blender-4.2.3-linux-x64/blender -b --python scripts/luna_render2.py > logs/render_$s.out 2>&1
  echo "RENDERED $s $(ls luna/preview/blender/$s | wc -l) $(date +%H:%M:%S)"
done
