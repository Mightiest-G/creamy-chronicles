#!/bin/bash
# rr.sh blend obj prefix joints.json
B=/workspace/tools/blender-4.2.3-linux-x64/blender
$B -b -P r_rest.py -- $1 $2 r/$3 2>&1 | grep rror
python3 drawj.py r/$3_f.png f $4 r/$3j_f.png; python3 drawj.py r/$3_s.png s $4 r/$3j_s.png
python3 -c "
from PIL import Image
a=Image.open('r/$3j_f.png');b=Image.open('r/$3j_s.png');c=Image.new('RGB',(2000,2000));c.paste(a,(0,0));c.paste(b,(1000,0));c.resize((1000,1000)).save('r/$3j.png')"
