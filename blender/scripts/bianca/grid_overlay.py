import sys
from PIL import Image,ImageDraw
f,cx,cz,S,out=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),sys.argv[5]
step=float(sys.argv[6]) if len(sys.argv)>6 else 0.01
im=Image.open(f).convert('RGB'); d=ImageDraw.Draw(im); W=im.width
import math
k0=math.ceil((cx-S/2)/step); k1=math.floor((cx+S/2)/step)
for k in range(k0,k1+1):
    x=(k*step-cx)/S*W+W/2; d.line([(x,0),(x,W)],fill=(90,90,255)); d.text((x+2,2),f'{k*step*100:.0f}',fill=(255,255,0))
k0=math.ceil((cz-S/2)/step); k1=math.floor((cz+S/2)/step)
for k in range(k0,k1+1):
    y=W/2-(k*step-cz)/S*W; d.line([(0,y),(W,y)],fill=(90,200,90)); d.text((2,y+2),f'{k*step:.2f}',fill=(255,255,0))
im.save(out,quality=90)
