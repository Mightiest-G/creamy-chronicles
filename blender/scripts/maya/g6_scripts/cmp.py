import sys
from PIL import Image, ImageDraw
# cmp.py out spot tag1,tag2,... views...
out,spot,tags=sys.argv[1],sys.argv[2],sys.argv[3].split(','); views=sys.argv[4:]
W=Image.new('RGB',(400*len(tags),400*len(views)))
for r,v in enumerate(views):
    for i,t in enumerate(tags):
        im=Image.open(f'z_{t}_{v}_{spot}.png' if False else f'z_{t}_{v}.png').convert('RGB').crop((150,150,750,750)).resize((400,400))
        ImageDraw.Draw(im).text((8,8),f'{t} {v}',fill=(255,255,0)); W.paste(im,(400*i,400*r))
W.save(out)
