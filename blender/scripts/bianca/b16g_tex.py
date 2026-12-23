# B16g textures (meshenv): (1) basecolor: fill pure-black unbaked texels inside/near any skin UV triangle (face specks = tiny UV islands left unbaked)
# by normalized-convolution inpainting; (2) normal: flatten the hipfix2 slot region (feathered) since the old normal detail there is the carved slot.
import json,numpy as np,sys
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import gaussian_filter,binary_dilation
D=json.load(open(sys.argv[1])); T='tex/'
bc=np.asarray(Image.open(T+'bianca16_basecolor_2k.png').convert('RGB')).astype(float); H,W=bc.shape[:2]
cov=Image.new('L',(W,H),0); dc=ImageDraw.Draw(cov)
hm=Image.new('L',(W,H),0); dh=ImageDraw.Draw(hm); hf=np.array(D['hf'])
for fv,u,m in zip(D['F'],D['U'],D['M']):
    if m!=0: continue
    pts=[(a*W,(1-b)*H) for a,b in u]; dc.polygon(pts,fill=255,outline=255)
    w=hf[fv].mean()
    if w>0: dh.polygon(pts,fill=int(255*w),outline=int(255*w))
cv=binary_dilation(np.asarray(cov)>0,iterations=2)
black=(bc.sum(2)<6)&cv
good=(~black)&(np.asarray(cov)>0)
out=bc.copy(); g=good.astype(float)
num=np.stack([gaussian_filter(bc[...,k]*g,3) for k in range(3)],2); den=gaussian_filter(g,3)[...,None]
fill=num/np.maximum(den,1e-6)
still=black&(den[...,0]<1e-3)
out[black]=fill[black]
# tiny islands that are entirely black: paint each with the mean colour of its 3D neighbour faces
F=D['F']; U=D['U']; M=D['M']
def tri_mean(img,u):
    a=np.array(u)*[W,H]; a[:,1]=H-a[:,1]; x0,y0=np.floor(a.min(0)).astype(int); x1,y1=np.ceil(a.max(0)).astype(int)
    x0=max(x0,0); y0=max(y0,0); x1=min(x1,W-1); y1=min(y1,H-1)
    return img[y0:y1+1,x0:x1+1].reshape(-1,3).mean(0) if x1>=x0 and y1>=y0 else np.zeros(3)
cols=[tri_mean(out,u) if m==0 else None for u,m in zip(U,M)]
isb=[c is not None and c.sum()<20 for c in cols]
vf={}
for fi,fv in enumerate(F):
    for v in fv: vf.setdefault(v,[]).append(fi)
fixed=0
pil=Image.fromarray(np.clip(out,0,255).astype(np.uint8)); dp=ImageDraw.Draw(pil)
for it in range(6):
    for fi in [i for i,b in enumerate(isb) if b]:
        nb=[j for v in F[fi] for j in vf[v] if j!=fi and not isb[j] and cols[j] is not None]
        if not nb: continue
        c=np.mean([cols[j] for j in nb],0); cols[fi]=c; isb[fi]=False; fixed+=1
        pts=[(a*W,(1-b)*H) for a,b in U[fi]]; dp.polygon(pts,fill=tuple(int(x) for x in c),outline=tuple(int(x) for x in c))
out=np.asarray(pil).astype(float)
print('black faces repainted from 3D neighbours',fixed,'left',sum(isb))
def pushpull(img,valid):
    # fill invalid texels from valid ones, coarse-to-fine (edge padding for mip-safe sampling)
    if min(img.shape[:2])<=2 or valid.all(): 
        m=img[valid].mean(0) if valid.any() else np.zeros(img.shape[2]); o=img.copy(); o[~valid]=m; return o
    h,w=img.shape[:2]; h2,w2=(h+1)//2,(w+1)//2
    pi=np.zeros((h2*2,w2*2,img.shape[2])); pv=np.zeros((h2*2,w2*2)); pi[:h,:w]=img*valid[...,None]; pv[:h,:w]=valid
    si=pi.reshape(h2,2,w2,2,-1).sum((1,3)); sv=pv.reshape(h2,2,w2,2).sum((1,3))
    ci=si/np.maximum(sv,1e-6)[...,None]; cvd=sv>0
    cf=pushpull(ci,cvd)
    up=np.repeat(np.repeat(cf,2,0),2,1)[:h,:w]
    o=img.copy(); o[~valid]=up[~valid]; return o
valid_bc=(np.asarray(cov)>0)&(out.sum(2)>=6)
out=pushpull(out,valid_bc)
print('edge padding: basecolor texels padded',int((~valid_bc).sum()))
print('basecolor black texels filled',int(black.sum()),'unfillable',int(still.sum()))
Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(T+'bianca16g_basecolor_2k.png')
nm=np.asarray(Image.open(T+'bianca16_normal_2k.png').convert('RGB')).astype(float)
hmask=np.asarray(hm.filter(ImageFilter.GaussianBlur(6))).astype(float)/255
flat=np.array([128,128,255],float)
nn=nm*(1-hmask[...,None])+flat*hmask[...,None]
nb_=(nm.sum(2)<60)&cv; nn[nb_]=flat; nn=pushpull(nn,(np.asarray(cov)>0)&~nb_); print('normal black texels set flat',int(nb_.sum()))
print('normal texels flattened (w>0.5)',int((hmask>0.5).sum()))
Image.fromarray(np.clip(nn,0,255).astype(np.uint8)).save(T+'bianca16g_normal_2k.png')
