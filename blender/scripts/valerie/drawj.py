# drawj.py img view joints.json out  (joints dict name->[x,y,z]); view f (x right) or s (y right)
import sys,json
from PIL import Image, ImageDraw
im=Image.open(sys.argv[1]).convert('RGB'); v=sys.argv[2]; J=json.load(open(sys.argv[3])); d=ImageDraw.Draw(im)
for k in range(0,21):
    y=2000-k*100; d.line([(0,y),(1000,y)],fill=(0,120,255),width=1); d.text((2,y-12),f"{k/10:.1f}",fill=(0,0,0))
for k in range(-5,6):
    x=500+k*100; d.line([(x,0),(x,2000)],fill=(0,120,255),width=1)
P={}
for n,p in J.items():
    h=p[0] if v=='f' else p[1]; P[n]=(500+h*1000,2000-p[2]*1000)
for n,(x,y) in P.items():
    d.ellipse([x-6,y-6,x+6,y+6],fill=(255,0,0),outline=(0,0,0))
im.save(sys.argv[4])
