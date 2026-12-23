# B6: occupancy (column parity) + narrow-band SDF from the watertight 1.6 mm remesh
import numpy as np, json, time
from scipy import ndimage as ndi
t0=time.time()
P=np.load('/workspace/project2/bianca_repair/work/cache/b_rm_P.npy'); T=np.load('/workspace/project2/bianca_repair/work/cache/b_rm_T.npy')
h=0.0016; M=10
lo=P.min(0)-M*h; hi=P.max(0)+M*h
n=np.ceil((hi-lo)/h).astype(int); print('grid',n,n.prod()/1e6)
A=P[T[:,0]];B=P[T[:,1]];C=P[T[:,2]]
# xy in voxel-centre units, tiny jitter to avoid exact hits
J=np.array([1.234e-4,2.345e-4])
ax=(A[:,:2]-lo[:2])/h-0.5+J; bx=(B[:,:2]-lo[:2])/h-0.5+J; cx=(C[:,:2]-lo[:2])/h-0.5+J
mn=np.floor(np.minimum(np.minimum(ax,bx),cx)).astype(int)+1; mx=np.floor(np.maximum(np.maximum(ax,bx),cx)).astype(int)
span=(mx-mn).max(); print('span',span)
D=np.zeros((n[0],n[1],n[2]+1),dtype=np.uint8)
den=(bx[:,1]-cx[:,1])*(ax[:,0]-cx[:,0])+(cx[:,0]-bx[:,0])*(ax[:,1]-cx[:,1])
ok=np.abs(den)>1e-12
tot=0
for di in range(span+1):
    for dj in range(span+1):
        ci=mn[:,0]+di; cj=mn[:,1]+dj
        m=ok&(ci<=mx[:,0])&(cj<=mx[:,1])
        idx=np.where(m)[0]
        px=ci[idx].astype(float); py=cj[idx].astype(float)
        l1=((bx[idx,1]-cx[idx,1])*(px-cx[idx,0])+(cx[idx,0]-bx[idx,0])*(py-cx[idx,1]))/den[idx]
        l2=((cx[idx,1]-ax[idx,1])*(px-cx[idx,0])+(ax[idx,0]-cx[idx,0])*(py-cx[idx,1]))/den[idx]
        l3=1-l1-l2
        inn=(l1>=0)&(l2>=0)&(l3>=0)
        idx=idx[inn]; l1=l1[inn]; l2=l2[inn]; l3=l3[inn]
        z=l1*A[idx,2]+l2*B[idx,2]+l3*C[idx,2]
        k=np.ceil((z-lo[2])/h-0.5).astype(int)
        k=np.clip(k,0,n[2])
        # xor toggles (np.add.at then &1)
        flat=np.ravel_multi_index((ci[idx],cj[idx],k),D.shape)
        cnt=np.bincount(flat,minlength=0)
        nz=np.nonzero(cnt)[0]
        Df=D.reshape(-1); Df[nz]^=(cnt[nz]&1).astype(np.uint8)
        tot+=len(idx)
print('crossings',tot,time.time()-t0)
occ=np.bitwise_xor.accumulate(D,axis=2)[:,:,:n[2]].astype(bool)
del D
# columns with odd parity leave occ at top -> detect
bad=occ[:,:,-1]
print('odd columns',bad.sum())
occ[bad]=False
# remove tiny bits / fill internal voids
lab,nl=ndi.label(occ); sz=np.bincount(lab.ravel()); sz[0]=0; keep=sz.argmax()
occ=lab==keep; del lab
print('components',nl,'kept size',sz[keep])
ext,ne=ndi.label(~occ); es=np.bincount(ext.ravel()); outside=ext==ext[0,0,0]; occ=~outside; del ext,outside
print('voids filled',ne-1)
np.save('/workspace/project2/bianca_repair/work/cache/b_occ.npy',occ)
json.dump(dict(lo=lo.tolist(),h=h,n=n.tolist()),open('/workspace/project2/bianca_repair/work/grid.json','w'))
# streak check: compare with xz parity is costly; report fill fraction
print('occ frac',occ.mean(),'vol m3',occ.sum()*h**3, time.time()-t0)
