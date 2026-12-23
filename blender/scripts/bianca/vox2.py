# B7: narrow-band SDF, crotch closing, weighted opening + blur, hand cut
import numpy as np, json, time
from scipy import ndimage as ndi
t0=time.time()
occ=np.load('/workspace/project2/bianca_repair/work/cache/b_occ.npy'); g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']; n=occ.shape
BN=json.load(open('bones.json'))
BAND=24
def edt_chunked(mask,margin=30,step=96):
    out=np.empty(mask.shape,np.float32)
    for x0 in range(0,mask.shape[0],step):
        a=max(0,x0-margin); b=min(mask.shape[0],x0+step+margin)
        d=ndi.distance_transform_edt(mask[a:b]).astype(np.float32)
        out[x0:min(x0+step,mask.shape[0])]=d[x0-a:x0-a+min(step,mask.shape[0]-x0)]
    return out
din=edt_chunked(occ); dout=edt_chunked(~occ)
s=np.where(occ,-(din-0.5),dout-0.5).astype(np.float32); del din,dout
np.clip(s,-BAND,BAND,out=s)   # voxel units
print('sdf',time.time()-t0,flush=True)
def coords(sl):
    ii=[np.arange(n[k])[sl[k]] for k in range(3)]
    X=lo[0]+(ii[0]+0.5)*h; Y=lo[1]+(ii[1]+0.5)*h; Z=lo[2]+(ii[2]+0.5)*h
    return np.meshgrid(X,Y,Z,indexing='ij')
def idx(p): return np.round((np.array(p)-lo)/h-0.5).astype(int)
def sm(x,a,b):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def crop(p0,p1):
    a=np.maximum(idx(p0),0); b=np.minimum(idx(p1),np.array(n)); return tuple(slice(a[k],b[k]) for k in range(3))
def redist_open(sub,r):
    er=sub< -r
    d=ndi.distance_transform_edt(~er).astype(np.float32)
    return np.minimum(d-r, BAND)
def redist_close(sub,r):
    di=sub< r
    d=ndi.distance_transform_edt(di).astype(np.float32)
    return np.where(di, r-d, sub)
# 1) crotch closing
sl=crop((-0.05,-0.17,0.66),(0.05,0.05,0.88)); X,Y,Z=coords(sl)
sub=s[sl].copy(); cl=redist_close(sub,5.0)
wc=(1-sm(np.abs(X),0.022,0.034))*(sm(Z,0.68,0.71))*(1-sm(Z,0.85,0.87))
s[sl]=wc*np.minimum(cl,sub)+(1-wc)*sub
print('crotch closing, voxels filled',int(((sub>0)&(s[sl]<=0)).sum()),flush=True)
nipR=np.array([-0.136,-0.207,1.167]); nipL=np.array([0.136,-0.207,1.167])
XS=np.array([-0.165,-0.04,1.32])
def capsule_d(X,Y,Z,a,b):
    a=np.array(a);b=np.array(b);ab=b-a;L=ab@ab
    t=np.clip(((X-a[0])*ab[0]+(Y-a[1])*ab[1]+(Z-a[2])*ab[2])/L,0,1)
    return np.sqrt((X-a[0]-t*ab[0])**2+(Y-a[1]-t*ab[1])**2+(Z-a[2]-t*ab[2])**2)
def hand_beyond(X,Y,Z,side):
    hd=np.array(BN[side+'Hand'][0]); fa=np.array(BN[side+'ForeArm'][0]); d=(hd-fa)/np.linalg.norm(hd-fa)
    return (X-hd[0])*d[0]+(Y-hd[1])*d[1]+(Z-hd[2])*d[2]
out=s.copy()
M=34; step=80
for x0 in range(0,n[0],step):
    a=max(0,x0-M); b=min(n[0],x0+step+M)
    sub=s[a:b]
    X,Y,Z=coords((slice(a,b),slice(None),slice(None)))
    w=np.ones(sub.shape,np.float32)
    w*=1-sm(Z,1.38,1.41)
    w*=sm(Z,0.11,0.15)
    for nip in (nipR,nipL):
        dn=np.sqrt((X-nip[0])**2+(Y-nip[1])**2+(Z-nip[2])**2); w*=sm(dn,0.022,0.036)
    for side in ('Left','Right'):
        w*=1-sm(hand_beyond(X,Y,Z,side),-0.03,-0.01)
    op=np.maximum(redist_open(sub,4.0),sub)
    base=sub*(1-w)+w*ndi.gaussian_filter(op,1.5)
    dX=np.sqrt((X-XS[0])**2+(Y-XS[1])**2+(Z-XS[2])**2)
    ws=1-sm(dX,0.045,0.065)
    for side in ('Left','Right'):
        dc=capsule_d(X,Y,Z,BN[side+'ForeArm'][0],BN[side+'Hand'][0])
        ws=np.maximum(ws,(1-sm(dc,0.05,0.07))*(1-sm(hand_beyond(X,Y,Z,side),-0.05,-0.035)))
    dcr=np.sqrt(X**2+((Y+0.08)/1.2)**2+(Z-0.77)**2); ws=np.maximum(ws,1-sm(dcr,0.05,0.08))
    if ws.max()>0:
        strong=ndi.gaussian_filter(np.maximum(redist_open(sub,6.0),sub),4.0)
        res=base*(1-ws)+ws*strong
    else: res=base
    out[x0:min(x0+step,n[0])]=res[x0-a:x0-a+min(step,n[0]-x0)]
    print('slab',x0,round(time.time()-t0,1),flush=True)
s=out; del out
for side in ('Left','Right'):
    hd=np.array(BN[side+'Hand'][0]); fa=np.array(BN[side+'ForeArm'][0])
    sl=crop(hd-0.16,hd+0.16); X,Y,Z=coords(sl)
    pl=hand_beyond(X,Y,Z,side)/h
    near=capsule_d(X,Y,Z,fa,hd+(hd-fa)*0.8)<0.07
    sub=s[sl]; s[sl]=np.where(near,np.maximum(sub,pl),sub)
np.save('/workspace/project2/bianca_repair/work/cache/b_sdf2.npy',s)
print('done',time.time()-t0)
