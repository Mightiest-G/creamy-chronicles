import sys
from PIL import Image
out=sys.argv[1]; fs=sys.argv[2:]; n=len(fs); cols=min(3,n); rows=(n+cols-1)//cols
ims=[Image.open(f).convert('RGB').resize((480,560)) for f in fs]
s=Image.new('RGB',(480*cols,560*rows),(60,60,60))
for k,i in enumerate(ims): s.paste(i,((k%cols)*480,(k//cols)*560))
s.save(out,quality=85)
