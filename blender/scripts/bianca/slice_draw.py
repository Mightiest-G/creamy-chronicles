import json,sys
from PIL import Image,ImageDraw
pts=json.load(open(sys.argv[1])); im=Image.new('RGB',(1500,500),'white'); d=ImageDraw.Draw(im)
for k,x,y,a in pts:
    X=k*500+250+x*900; Y=250+y*900; d.ellipse((X-1.5,Y-1.5,X+1.5,Y+1.5),fill='red' if a else 'black')
for k,z in enumerate(sys.argv[3].split(',')): d.text((k*500+10,10),'z='+z+' x right, y down = back',fill='blue')
im.save(sys.argv[2])
