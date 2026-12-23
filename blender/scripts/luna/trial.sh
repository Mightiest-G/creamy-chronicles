#!/bin/bash
# usage: trial.sh <state> <tag> [ENV=VAL ...]  -> /tmp/r2_<state>_<tag>.blend + gates (one Blender at a time)
cd /workspace/project2/cast300k
BL=/workspace/tools/blender-4.2.3-linux-x64/blender
S=$1; T=$2; shift 2
while pgrep -f "python scripts/luna_" >/dev/null; do sleep 20; done
env DW=1.0 SHZ=0.07 STATE=$S WMODE=heat OUTBLEND=/tmp/r2_${S}_$T.blend "$@" timeout 1200 $BL -b --python scripts/luna_pipe.py > logs/pipe_${S}_$T.out 2>&1
grep -o "Error.*\|Traceback.*\|heat .*\|NOCUT.*\|fusion.*" logs/pipe_${S}_$T.out | cut -c1-220
BLEND=/tmp/r2_${S}_$T.blend TAG=${S}_$T timeout 900 $BL -b --python scripts/luna_post.py 2>&1 | grep GATE | cut -c1-120
