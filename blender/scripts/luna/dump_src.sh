#!/bin/bash
cd /workspace/project2/cast300k; B=/workspace/tools/blender-4.2.3-linux-x64/blender
for s in underwear nude; do env DW=1.0 SHZ=0.07 WMODE=heat ARMAX=1.6 LOOSEMAX=3000 SMIT=24 RSMOOTH=20 STATE=$s DUMP_SRC=$PWD/luna/work/r5/src_$s.npz $B -b --python scripts/luna_pipe.py 2>&1 | grep -E "dumped|Error|Trace"; done
echo DUMP_DONE
