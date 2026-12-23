#!/usr/bin/env python3
"""GLB texture post-process for the Luna skin states (round 2, Dec 15 2026).
usage: luna_tex_fix.py IN.glb OUT.glb --src SOURCE_300k.glb [--ref REF.glb] [--nude] [--legspots]
 - gutter fill: texels outside the source UV islands (black gutters) are push-pull filled from the islands
   (stops black seam stripes after decimation / mip-mapping)
 - normal + rm downscaled to 1024 (budget); basecolor stays 2048; all JPEG q90
 - --nude: skin tone matched to REF skin (mean/std per channel on a skin mask), baked highlights compressed,
   roughness on skin remapped to REF skin level, metal 0 on skin
 - --legspots: small dark blotches on leg skin (UV region of faces below the crotch) blended to the local skin
"""
import sys, json, struct, io, argparse
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
ap=argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--src',required=True)
ap.add_argument('--ref'); ap.add_argument('--nude',action='store_true'); ap.add_argument('--legspots',action='store_true'); ap.add_argument('--eyes',action='store_true')
A=ap.parse_args()
def load(p):
    b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); o=20+n
    bl=struct.unpack('<I',b[o:o+4])[0]; return j, b[o+8:o+8+bl]
CT={5126:('f',4),5125:('I',4),5123:('H',2),5121:('B',1)}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def acc(j,bin_,i):
    a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]; f,s=CT[a['componentType']]; nc=NC[a['type']]
    o=bv.get('byteOffset',0)+a.get('byteOffset',0); st=bv.get('byteStride',s*nc)
    dt=np.dtype({'f':'<f4','I':'<u4','H':'<u2','B':'u1'}[f])
    if st==s*nc: return np.frombuffer(bin_,dtype=dt,count=a['count']*nc,offset=o).reshape(a['count'],nc)
    raw=np.frombuffer(bin_,dtype='u1',count=st*a['count'],offset=o).reshape(a['count'],st)[:,:s*nc]
    return raw.copy().view(dt).reshape(a['count'],nc)
def images(j,bin_):
    out={}
    for k,im in enumerate(j['images']):
        bv=j['bufferViews'][im['bufferView']]; o=bv.get('byteOffset',0)
        out[k]=Image.open(io.BytesIO(bin_[o:o+bv['byteLength']])).convert('RGB')
    return out
def char_mat(j):
    for i,m in enumerate(j['materials']):
        if 'rifle' not in m.get('name','').lower(): return i
    return 0
def kind(j,k):
    m=j['materials'][char_mat(j)]; pb=m['pbrMetallicRoughness']; tex=lambda t: j['textures'][t['index']]['source']
    if 'normalTexture' in m and tex(m['normalTexture'])==k: return 'normal'
    if tex(pb['baseColorTexture'])==k: return 'base'
    if 'metallicRoughnessTexture' in pb and tex(pb['metallicRoughnessTexture'])==k: return 'rm'
def uv_mask(j,bin_,W,H,sel=None):
    """raster the UV triangles (optionally only faces where sel(positions) is true) to a bool mask"""
    m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
    for me in j['meshes']:
        for pr in me['primitives']:
            uv=acc(j,bin_,pr['attributes']['TEXCOORD_0']); ix=acc(j,bin_,pr['indices']).reshape(-1,3)
            if sel is not None:
                P=acc(j,bin_,pr['attributes']['POSITION']); ix=ix[sel(P[ix])]
            px=uv*np.array([W,H])
            for t in px[ix]: d.polygon([tuple(t[0]),tuple(t[1]),tuple(t[2])],fill=255)
    return np.asarray(m)>0
def pushpull(img,mask):
    cs=[img.astype(np.float32)]; ws=[mask.astype(np.float32)]
    while min(ws[-1].shape)>1:
        c,w=cs[-1],ws[-1]; h,wd=w.shape; h2,w2=(h+1)//2,(wd+1)//2
        cp=np.zeros((h2*2,w2*2,c.shape[2]),np.float32); wp=np.zeros((h2*2,w2*2),np.float32); cp[:h,:wd]=c*w[...,None]; wp[:h,:wd]=w
        csum=cp.reshape(h2,2,w2,2,-1).sum((1,3)); wsum=wp.reshape(h2,2,w2,2).sum((1,3))
        cs.append(csum/np.maximum(wsum,1e-6)[...,None]); ws.append((wsum>0).astype(np.float32))
    fill=cs[-1]
    for c,w in zip(reversed(cs[:-1]),reversed(ws[:-1])):
        h,wd=w.shape; up=np.repeat(np.repeat(fill,2,0),2,1)[:h,:wd]
        fill=np.where(w[...,None]>0,c,up)
    return fill
def skin_mask(a):
    r,g,b=a[...,0],a[...,1],a[...,2]; mx=a.max(-1); mn=a.min(-1); sat=(mx-mn)/(mx+1e-6)
    return (r>g)&(g>b)&(sat>0.2)&(sat<0.8)&(mx>0.30)&((r-g)>0.06)
def mblur(x,m,s):
    m=m.astype(np.float32); num=ndi.gaussian_filter(x*m[...,None] if x.ndim==3 else x*m,(s,s,0) if x.ndim==3 else s); den=ndi.gaussian_filter(m,s)
    return num/np.maximum(den,1e-4)[...,None] if x.ndim==3 else num/np.maximum(den,1e-4)
j,bin_=load(A.inp); sj,sbin=load(A.src); ims=images(j,bin_); log=[]
kinds={kind(j,k):k for k in ims}
W,H=ims[kinds['base']].size
valid=uv_mask(sj,sbin,W,H); valid=ndi.binary_erosion(valid,iterations=1)
log.append('valid texels %.3f'%valid.mean())
base=np.asarray(ims[kinds['base']],np.float32)/255; rm=np.asarray(ims[kinds['rm']].resize((W,H)),np.float32)/255
sk=skin_mask(base)&valid
if A.nude and A.ref:
    rj,rbin=load(A.ref); rims=images(rj,rbin); rk={kind(rj,k):k for k in rims}
    rb=np.asarray(rims[rk['base']],np.float32)/255; rr=np.asarray(rims[rk['rm']].resize(rims[rk['base']].size),np.float32)/255
    rs=skin_mask(rb); rmu=rb[rs].mean(0); rsd=rb[rs].std(0); rrough=rr[rs][:,1].mean()
    # compress baked highlights on skin first (positive detail vs a 6 px masked blur)
    bl=mblur(base,sk,6); det=base-bl; lum=det.mean(-1,keepdims=True)
    base=np.where((sk[...,None])&(lum>0), bl+det*0.35, base)
    mu=base[sk].mean(0); sd=base[sk].std(0)
    nb=(base-mu)/np.maximum(sd,1e-4)*rsd+rmu
    base=np.where(sk[...,None], np.clip(nb,0,1), base)
    g=rm[...,1]; gm=g[sk].mean()
    rm[...,1]=np.where(sk, np.clip(rrough+(g-gm)*0.5,0.3,0.85), g); rm[...,2]=np.where(sk, 0.0, rm[...,2])
    log.append('nude: skin %.3f mean %s->%s rough %.3f->%.3f'%(sk.mean(),np.round(mu*255),np.round(base[sk].mean(0)*255),gm,rm[...,1][sk].mean()))
if A.legspots:
    legs=uv_mask(sj,sbin,W,H,sel=lambda T: T[:,:,1].max(1)<0.78)&valid
    lsk=legs&skin_mask(base)
    bl=mblur(base,lsk,10); dl=(base-bl).mean(-1)
    spot=lsk&(dl<-0.06); spot=ndi.binary_dilation(spot,iterations=2)&legs
    lab,n=ndi.label(spot); sizes=ndi.sum(spot,lab,range(1,n+1)); keep=np.isin(lab,1+np.where(sizes<4000)[0])
    soft=ndi.gaussian_filter(keep.astype(np.float32),1.5)[...,None]
    base=base*(1-soft)+bl*soft
    log.append('legspots: leg texels %d, blotches %d (%d texels)'%(legs.sum(),int((sizes<4000).sum()),keep.sum()))
if A.eyes:
    # round 3: iris colour -> dark brown (look bible: "almond dark eyes"; damaged already brown, intact/nude were grey)
    MI=char_mat(j); Pp=[];Uu=[];Ii=[]; nv=0
    for me_ in j['meshes']:
        for pr in me_['primitives']:
            if pr.get('material',0)!=MI: continue
            Pp.append(acc(j,bin_,pr['attributes']['POSITION'])); Uu.append(acc(j,bin_,pr['attributes']['TEXCOORD_0'])); Ii.append(acc(j,bin_,pr['indices']).reshape(-1,3)+nv); nv+=len(Pp[-1])
    Pp=np.concatenate(Pp); Uu=np.concatenate(Uu); Ii=np.concatenate(Ii); top=Pp[:,1].max(); c=Pp[Ii].mean(1)
    box=(c[:,1]>top-0.174)&(c[:,1]<top-0.139)&(np.abs(c[:,0])>0.016)&(np.abs(c[:,0])<0.060)&(c[:,2]>0.0)
    bi=np.flatnonzero(box); cell=np.floor(c[bi,:2]/0.005).astype(int); front=np.zeros(len(bi),bool)
    keys={}
    for n_,(k1,k2) in enumerate(map(tuple,cell)): keys[(k1,k2)]=max(keys.get((k1,k2),-9),c[bi[n_],2])
    for n_,(k1,k2) in enumerate(map(tuple,cell)): front[n_]=c[bi[n_],2]>=keys[(k1,k2)]-0.006
    sel=bi[front]
    m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
    for t in (Uu[Ii[sel]]*np.array([W,H])): d.polygon([tuple(t[0]),tuple(t[1]),tuple(t[2])],fill=255)
    em=ndi.binary_dilation(np.asarray(m)>0,iterations=2)
    mx=base.max(-1); mn=base.min(-1); sat=(mx-mn)/(mx+1e-6)
    iris=em&~skin_mask(base)&(mx>0.16)&(mx<0.86)&(sat<0.40)
    lab,n=ndi.label(iris); 
    if n:
        sizes=ndi.sum(iris,lab,range(1,n+1)); iris=np.isin(lab,1+np.where(sizes>=6)[0])
    L=base.mean(-1); Lm=float(L[iris].mean()) if iris.any() else 1
    tgt=np.array([0.33,0.20,0.12])
    newc=np.clip(tgt[None,None,:]*(L/Lm)[...,None]*1.0,0,1)
    soft=ndi.gaussian_filter(iris.astype(np.float32),0.8)[...,None]
    before=base[iris].mean(0) if iris.any() else np.zeros(3)
    base=base*(1-soft)+newc*soft
    log.append('eyes: %d eye-region faces, iris texels %d, mean %s -> %s'%(len(sel),int(iris.sum()),np.round(before*255),np.round(base[iris].mean(0)*255) if iris.any() else '-'))
out={}
out[kinds['base']]=pushpull(base,valid)
out[kinds['rm']]=pushpull(rm,valid)
out[kinds['normal']]=pushpull(np.asarray(ims[kinds['normal']].resize((W,H)),np.float32)/255,valid)
def enc(a,size):
    im=Image.fromarray((np.clip(a,0,1)*255+0.5).astype(np.uint8)); 
    if size!=im.size[0]: im=im.resize((size,size),Image.LANCZOS)
    bb=io.BytesIO(); im.save(bb,'JPEG',quality=90); return bb.getvalue()
newb={kinds['base']:enc(out[kinds['base']],W), kinds['rm']:enc(out[kinds['rm']],1024), kinds['normal']:enc(out[kinds['normal']],1024)}
# rebuild BIN
imgbv={im['bufferView']:k for k,im in enumerate(j['images'])}
chunks=[]; off=0
for i,bv in enumerate(j['bufferViews']):
    data=newb[imgbv[i]] if (i in imgbv and imgbv[i] in newb) else bin_[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
    pad=(-off)%4; chunks.append(b'\0'*pad); off+=pad
    bv['byteOffset']=off; bv['byteLength']=len(data); chunks.append(data); off+=len(data)
for k in newb: j['images'][k]['mimeType']='image/jpeg'
nb=b''.join(chunks); nb+=b'\0'*((-len(nb))%4); j['buffers'][0]['byteLength']=len(nb)
js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*((-len(js))%4)
glb=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(nb))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(nb),0x004E4942)+nb
open(A.out,'wb').write(glb); print('TEXFIX', A.out, len(glb), '; '.join(log))
