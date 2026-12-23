#!/bin/bash
# usage: run_state.sh <state>   pipeline + gates + GLB export, one Blender at a time.
# The fusion cut is not fully deterministic (bmesh set order), so retry up to 3 times until all 5 gates pass.
cd /workspace/project2/cast300k
BL=/workspace/tools/blender-4.2.3-linux-x64/blender
S=$1
while pgrep -x blender >/dev/null; do sleep 30; done
for try in 1 2 3; do
  DW=1.0 SHZ=0.07 STATE=$S WMODE=heat timeout 1200 $BL -b --python-exit-code 7 --python scripts/luna_pipe.py > logs/pipe_$S.out 2>&1 || { echo "PIPE_FAIL $S try$try"; continue; }
  BLEND=$PWD/luna/work/luna_$S.blend TAG=luna_${S}_try$try timeout 900 $BL -b --python-exit-code 7 --python scripts/luna_post.py > logs/post_$S.out 2>&1 || { echo "POST_FAIL $S try$try"; continue; }
  grep GATE logs/post_$S.out
  if ! grep -q "FAIL" logs/post_$S.out; then
    BLEND=$PWD/luna/work/luna_$S.blend TAG=luna_${S}_v1 OUTGLB=$PWD/luna/export/char_luna_${S}_test.glb timeout 900 $BL -b --python-exit-code 7 --python scripts/luna_post.py > logs/post_$S.out 2>&1
    grep EXPORTED logs/post_$S.out; echo "STATE_DONE $S try$try $(date +%H:%M:%S)"; exit 0
  fi
  echo "GATES_FAIL $S try$try"
done
echo "STATE_GAVEUP $S $(date +%H:%M:%S)"
