import numpy as np, json
from PIL import Image
occ=np.load('/workspace/project2/bianca_repair/work/cache/b_occ.npy'); g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']
def idx(p): return np.round((np.array(p)-lo)/h-0.5).astype(int)
a=idx((-0.09,-0.20,1.38)); b=idx((0.09,0.1,1.66))
sub=occ[a[0]:b[0],a[1]:b[1],a[2]:b[2]]
first=np.argmax(sub,axis=1).astype(float)  # (x,z)
has=sub.any(1); first[~has]=np.nan
y=lo[1]+(first+a[1]+0.5)*h
np.save('/tmp/face_depth.npy',y)
v=np.nan_to_num(y,nan=np.nanmax(y)); lo_,hi_=np.nanpercentile(y,1),np.nanpercentile(y,60)
im=np.clip((v-lo_)/(hi_-lo_),0,1)
im=(255*(1-im)).astype(np.uint8).T[::-1]
img=Image.fromarray(im).resize((im.shape[1]*6,im.shape[0]*6),Image.BICUBIC).convert('RGB'); px=img.load()
for xx in np.arange(-0.08,0.09,0.01):
    c=int((xx+0.09)/h*6)
    for r in range(img.height): px[c,r]=(255,0,0) if abs(xx)<1e-6 else (90,90,255)
for zz in np.arange(1.39,1.66,0.01):
    rr=int((1.66-zz)/h*6)
    for cc in range(img.width): px[cc,rr]=(255,0,0) if abs(zz-1.5)<1e-6 else (90,200,90)
img.save('prev/face_depth.jpg',quality=90); print(img.size)
# print the y at grid points
for zz in np.arange(1.60,1.44,-0.01):
    k=int((zz-1.38)/h)
    row=[]
    for xx in np.arange(-0.06,0.065,0.01):
        i=int((xx+0.09)/h); row.append(f'{y[i,k]*1000:6.0f}')
    print(f'{zz:.2f}',' '.join(row))
