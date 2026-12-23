#!/bin/bash
# full rebuild: fit -> pose transfer -> unpose -> rest transfer -> build candidate blend ($1)
set -e
cd /workspace/project2/tripo_nude/work
B=/workspace/tools/blender-4.2.3-linux-x64/blender; PY=/workspace/tools/meshenv/bin/python
python3 fit.py > /dev/null
$B -b -P s3_fit.py 2>&1 | grep -E "rest bounds|Error" || true
$B -b -P s3a_export.py 2>&1 | grep -E "^ok|Error" || true
$PY xfer.py $PWD/xfer_in.npz $PWD/xfer_out.npz pose 30 2>&1 | grep -E "islands|Error" || true
$B -b -P s3b_apply.py -- $PWD/s3_rest2.blend 2>&1 | grep -E "bridge|Error" || true
$B -b -P s4a_export.py 2>&1 | grep -E "^ok|Error" || true
$PY xfer.py $PWD/xfer_rest_in.npz $PWD/xfer_rest_out.npz restseg 3 2>&1 | grep -E "Error" || true
$B -b -P s4b_build.py -- $PWD/$1 2>&1 | grep -E "breast|final|Error" || true
