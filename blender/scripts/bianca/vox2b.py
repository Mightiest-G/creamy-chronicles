# B8: exact-band SDF + targeted edits
import numpy as np, json, time
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
t0=time.time(); C='/workspace/project2/bianca_repair/work/cache'
g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']; n=tuple(g['n'])
BN=json.load(open('bones.json')); BAND=24
s=np.load(C+'/b_s0.npy'); band=np.load(C+'/b_band.npy'); D=np.load(C+'/b_bandD.npy')
sf=s.reshape(-1); sf[band]=np.sign(sf[band])*D/h; del band,D
def coords(sl):
    ii=[np.arange(n[k])[sl[k]] for k in range(3)]
    return np.meshgrid(*[lo[k]+(ii[k]+0.5)*h for k in range(3)],indexing='ij')
def idx(p): return np.round((np.array(p)-lo)/h-0.5).astype(int)
def sm(x,a,b):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def crop(p0,p1):
    a=np.maximum(idx(p0),0); b=np.minimum(idx(p1),np.array(n)); return tuple(slice(a[k],b[k]) for k in range(3))
def opened(sub,r):
    d=ndi.distance_transform_edt(~(sub< -r)).astype(np.float32); return np.maximum(np.minimum(d-r,BAND),-r)
def closed(sub,r):
    di=sub<r; d=ndi.distance_transform_edt(di).astype(np.float32); return np.where(di,r-d,sub)
def capsule_d(X,Y,Z,a,b):
    a=np.array(a);b=np.array(b);ab=b-a;L=ab@ab
    t=np.clip(((X-a[0])*ab[0]+(Y-a[1])*ab[1]+(Z-a[2])*ab[2])/L,0,1)
    return np.sqrt((X-a[0]-t*ab[0])**2+(Y-a[1]-t*ab[1])**2+(Z-a[2]-t*ab[2])**2)
def hand_beyond(X,Y,Z,side):
    hd=np.array(BN[side+'Hand'][0]); fa=np.array(BN[side+'ForeArm'][0]); d=(hd-fa)/np.linalg.norm(hd-fa)
    return (X-hd[0])*d[0]+(Y-hd[1])*d[1]+(Z-hd[2])*d[2]
# A) hands
SP=np.load(C+'/b_srcP.npy'); SL=np.load(C+'/b_srcL.npy'); kt=cKDTree(SP)
for side,lab in (('Left',1),('Right',2)):
    hd=np.array(BN[side+'Hand'][0]); fa=np.array(BN[side+'ForeArm'][0]); tip=np.array(BN[side+'HandMiddle3'][1])
    sl=crop(hd-0.14,hd+0.14); X,Y,Z=coords(sl); sub=s[sl].copy()
    pts=np.stack([X.ravel(),Y.ravel(),Z.ravel()],1); L=np.zeros(len(pts),np.int8)
    dd,ii=kt.query(pts); L=np.where(dd<0.02,SL[ii],0).reshape(sub.shape)
    ax=capsule_d(X,Y,Z,(fa+hd)/2,tip+(tip-hd)*0.3)
    handm=((L==lab)&(ax<0.06))|(ax<0.022)
    pl=hand_beyond(X,Y,Z,side)/h+3.0
    s[sl]=np.where(handm,np.maximum(sub,pl),sub)
    print(side,'hand cut voxels',int(((sub<=0)&(s[sl]>0)).sum()),flush=True)
# B) crotch rebuild base: opening r=14 (removes lump/flap), closing r=10 (fills slots/cavity), blur
C0=np.array([0.0,-0.09,0.775])
sl=crop(C0-0.11,C0+0.11); X,Y,Z=coords(sl); sub=s[sl].copy()
e=np.sqrt(((X-C0[0])/0.06)**2+((Y-C0[1])/0.07)**2+((Z-C0[2])/0.065)**2)
w=1-sm(e,0.7,1.2)
o=sub
c=closed(o,10.0); c=np.minimum(c,o)
cb=ndi.gaussian_filter(c,3.0)
s[sl]=w*cb+(1-w)*sub
print('crotch sign changes',int(((sub<=0)!=(s[sl]<=0)).sum()),flush=True)
# C) strong zones
XS=np.array([-0.165,-0.04,1.32])
zones=[('shoulder',XS-0.08,XS+0.08)]
for side in ('Left','Right'):
    a=np.array(BN[side+'ForeArm'][0]); b=np.array(BN[side+'Hand'][0]); t=np.array(BN[side+'HandMiddle3'][1])
    zones.append((side+'forearm',np.minimum(a,b)-0.08,np.maximum(a,b)+0.08))
    zones.append((side+'thigh',np.minimum(b,t)-0.09,np.maximum(b,t)+0.09))
for name,p0,p1 in zones:
    sl=crop(p0,p1); X,Y,Z=coords(sl); sub=s[sl].copy()
    if name=='shoulder': w=1-sm(np.sqrt((X-XS[0])**2+(Y-XS[1])**2+(Z-XS[2])**2),0.045,0.065)
    elif 'forearm' in name:
        side=name.replace('forearm',''); w=1-sm(capsule_d(X,Y,Z,BN[side+'ForeArm'][0],BN[side+'Hand'][0]),0.05,0.07)
    else:
        side=name.replace('thigh',''); w=1-sm(capsule_d(X,Y,Z,BN[side+'Hand'][0],BN[side+'HandMiddle3'][1]),0.06,0.085)
    o=np.maximum(opened(sub,6.0),sub)
    s[sl]=w*ndi.gaussian_filter(o,3.0)+(1-w)*sub
    print(name,'done',flush=True)
# D) mild global lump removal
nipR=np.array([-0.136,-0.207,1.167]); nipL=np.array([0.136,-0.207,1.167])
out=s.copy(); M=24; step=80
for x0 in range(0,n[0],step):
    a=max(0,x0-M); b=min(n[0],x0+step+M); sub=s[a:b]
    X,Y,Z=coords((slice(a,b),slice(None),slice(None)))
    w=np.ones(sub.shape,np.float32); w*=1-sm(Z,1.38,1.41); w*=sm(Z,0.11,0.15)
    for nip in (nipR,nipL): w*=sm(np.sqrt((X-nip[0])**2+(Y-nip[1])**2+(Z-nip[2])**2),0.022,0.036)
    o=np.maximum(opened(sub,4.0),sub)
    diff=ndi.gaussian_filter((o-sub).astype(np.float32),1.5)
    ch=sm(diff,0.15,0.6)*w
    res=sub*(1-ch)+ch*ndi.gaussian_filter(o,2.0)
    out[x0:min(x0+step,n[0])]=res[x0-a:x0-a+min(step,n[0]-x0)]
np.save(C+'/b_sdf3.npy',out); print('vox2b done',time.time()-t0)
