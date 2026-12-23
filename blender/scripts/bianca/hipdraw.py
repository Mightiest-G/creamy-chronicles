import json,sys,math
from PIL import Image,ImageDraw
D=json.load(open(sys.argv[1])); EXC=38
im=Image.new('RGB',(450*len(D)//3*1+450*0,1),'white')
cols=3; rows=(len(D)+2)//3; im=Image.new('RGB',(450*cols,330*rows),'white'); d=ImageDraw.Draw(im)
for n,S in enumerate(D):
    ox=(n%cols)*450+225; oy=(n//cols)*330+165; sc=900
    for x,y in S['pts']: d.ellipse((ox+x*sc-1,oy+y*sc-1,ox+x*sc+1,oy+y*sc+1),fill='black')
    for s,(cf,c0) in S['fits'].items():
        s=int(s)
        for i in range(-90,91,2):
            th=math.radians(i); r=cf[0]+cf[1]*th+cf[2]*th*th
            x=c0[0]+s*r*math.cos(th); y=c0[1]+r*math.sin(th)
            d.point((ox+x*sc,oy+y*sc),fill='red' if abs(i)<EXC else 'green')
    d.text((ox-215,oy-160),f"z={S['k']/100}",fill='blue')
im.save(sys.argv[2])
