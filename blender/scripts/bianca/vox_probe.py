import numpy as np, json
from scipy import ndimage as ndi
from PIL import Image
occ=np.load('/workspace/project2/bianca_repair/work/cache/b_occ.npy'); g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']
def idx(p): return np.round((np.array(p)-lo)/h-0.5).astype(int)
def ball(r):
    a=np.arange(-r,r+1); X,Y,Z=np.meshgrid(a,a,a,indexing='ij'); return X**2+Y**2+Z**2<=r*r
def crop(p0,p1):
    a=idx(p0); b=idx(p1); return (slice(a[0],b[0]),slice(a[1],b[1]),slice(a[2],b[2])),a
for name,p0,p1,r in [('shoulderR',(-0.30,-0.14,1.15),(-0.05,0.12,1.48),5),('shoulderL',(0.05,-0.14,1.15),(0.30,0.12,1.48),5),
                     ('armR',(-0.32,-0.12,0.85),(-0.12,0.12,1.2),4),('armL',(0.12,-0.12,0.85),(0.32,0.12,1.2),4)]:
    sl,a=crop(p0,p1); c=occ[sl]
    op=ndi.binary_opening(c,structure=ball(r))
    d=c&~op
    lab,nl=ndi.label(d); 
    out=[]
    for k in range(1,nl+1):
        w=np.argwhere(lab==k)
        if len(w)<30: continue
        cen=lo+(w.mean(0)+a+0.5)*h
        out.append((len(w),np.round(cen,3).tolist(),np.round((w.max(0)-w.min(0))*h,3).tolist()))
    out.sort(key=lambda x:-x[0]); print(name,out[:8])
# sagittal images
for x in (0.0,0.008,-0.008):
    i=idx((x,0,0))[0]; im=occ[i].T[::-1]  # rows=z top-high, cols=y
    zlo,zhi=0.55,0.92; ylo,yhi=-0.17,0.12
    a=idx((x,ylo,zlo)); b=idx((x,yhi,zhi))
    sub=occ[i,a[1]:b[1],a[2]:b[2]].T[::-1].astype(np.uint8)*200+30
    img=Image.fromarray(sub).resize((sub.shape[1]*3,sub.shape[0]*3),Image.NEAREST).convert('RGB')
    px=img.load()
    for yy in np.arange(-0.16,0.12,0.02):
        c=int((yy-ylo)/h*3)
        for r in range(img.height): px[c,r]=(255,0,0) if abs(yy)<1e-6 else (120,120,255)
    for zz in np.arange(0.56,0.92,0.02):
        rr=int((zhi-zz)/h*3)
        for cc in range(img.width): px[cc,rr]=(255,0,0) if abs(zz-0.8)<1e-6 else (120,200,120)
    img.save(f'prev/occ_sag_{x:+.3f}.png')
