import numpy as np,json
from scipy import ndimage as ndi
g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']; n=g['n']
s=np.load('cache/b_sdf6.npy',mmap_mode='r')
def idx(p): return np.round((np.array(p)-lo)/h-0.5).astype(int)
a=np.maximum(idx((-0.16,-0.22,1.14)),0); b=np.minimum(idx((0.2,0.2,1.50)),n)
sub=np.asarray(s[a[0]:b[0],a[1]:b[1],a[2]:b[2]])
r=12; ins=sub<0; er=ndi.distance_transform_edt(ins)>r; d=ndi.distance_transform_edt(~er); op=d<=r
B=ins&~op; B=ndi.binary_opening(B,iterations=1)
lab,nl=ndi.label(B); sz=np.bincount(lab.ravel()); sz[0]=0
Z=lo[2]+(np.arange(a[2],b[2])+0.5)*h
keep=[]
for k in np.argsort(-sz)[:12]:
    if sz[k]<50: continue
    w=np.argwhere(lab==k); c=lo+(w.mean(0)+a+0.5)*h; mn=lo+(w.min(0)+a+0.5)*h; mx=lo+(w.max(0)+a+0.5)*h
    print(k,sz[k],np.round(c,3),np.round(mn,3),np.round(mx,3))
np.savez('cache/b_braid.npz',lab=lab.astype(np.int16),a=a)
