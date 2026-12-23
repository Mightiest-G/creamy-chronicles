# B9d: restore the lower forearms (lost to an over-wide wrist/thigh smoothing zone in v3) from the exact SDF, re-cut at the wrist
import numpy as np,json
C='cache'; g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']; n=g['n']; BN=json.load(open('bones.json'))
s=np.load(C+'/b_sdf6.npy'); s0=np.load(C+'/b_s0.npy',mmap_mode='r')
band=np.load(C+'/b_band.npy'); D=np.load(C+'/b_bandD.npy')
def idx(p): return np.round((np.array(p)-lo)/h-0.5).astype(int)
for side in ('Left','Right'):
    hh=np.array(BN[side+'Hand'][0]); fa=np.array(BN[side+'ForeArm'][0]); d=(hh-fa)/np.linalg.norm(hh-fa)
    a=np.maximum(idx(np.minimum(hh,fa)-0.07),0); b=np.minimum(idx(np.maximum(hh,fa)+0.07),n)
    sl=tuple(slice(a[k],b[k]) for k in range(3))
    se=np.array(s0[sl],dtype=np.float32)
    # exact band values inside this crop
    flat=np.ravel_multi_index(tuple(np.meshgrid(*[np.arange(a[k],b[k]) for k in range(3)],indexing='ij')),n).ravel()
    pos=np.searchsorted(band,flat); pos=np.clip(pos,0,len(band)-1); hit=band[pos]==flat
    sef=se.ravel(); sef[hit]=np.sign(sef[hit])*D[pos[hit]]/h; se=sef.reshape(se.shape)
    X,Y,Z=np.meshgrid(*[lo[k]+(np.arange(a[k],b[k])+0.5)*h for k in range(3)],indexing='ij')
    t=(X-hh[0])*d[0]+(Y-hh[1])*d[1]+(Z-hh[2])*d[2]
    rx=X-hh[0]-t*d[0]; ry=Y-hh[1]-t*d[1]; rz=Z-hh[2]-t*d[2]; rad=np.sqrt(rx*rx+ry*ry+rz*rz)
    mask=(rad<0.05)&(t>-0.12)&(t<0.002)
    pl=t/h+3.0
    sec=np.maximum(se,pl)
    sub=s[sl]; new=np.where(mask,np.minimum(sub,sec),sub)
    s[sl]=new
    print(side,'restored voxels',int(((sub>0)&(new<=0)).sum()))
np.save(C+'/b_sdf7.npy',s)
