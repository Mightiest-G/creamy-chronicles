#!/bin/bash
# usage: g3_trial.sh <name> <spot>  -> renders rest,idle,aim + exports + gates
BL=/workspace/tools/blender-4.2.3-linux-x64/blender; cd /workspace/project2/maya_repair/work/g6
TAG=z_$1 POSES=rest,idle,aim SPOT=$2 timeout 600 $BL -b $1.blend --python-exit-code 7 --python scripts/g3_zoom_render.py 2>&1 | grep -E "Error"
OUTGLB=$PWD/try_$1.glb timeout 600 $BL -b $1.blend --python-exit-code 7 --python scripts/g6_export_clips.py 2>&1 | grep -E "Error"
GLB=$PWD/try_$1.glb TAG=$1 timeout 600 $BL -b --python-exit-code 7 --python ../g1/scripts/g1_gates_glb.py 2>&1 | grep -E "GATE|SUMMARY"
