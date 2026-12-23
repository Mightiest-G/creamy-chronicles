import numpy as np, json, sys
from skimage import measure
C='/workspace/project2/bianca_repair/work/cache'
g=json.load(open('grid.json')); lo=np.array(g['lo']); h=g['h']
s=np.load(C+'/'+sys.argv[1],mmap_mode='r')
x=float(sys.argv[2]) if len(sys.argv)>2 else 0.0
i=int(round((x-lo[0])/h-0.5))
A=np.asarray(s[i]).astype(float)  # (y,z)
cs=measure.find_contours(A,0.0)
best=max(cs,key=len)
yz=lo[1:]+(best+0.5)*h
m=(yz[:,1]>0.55)&(yz[:,1]<0.88)&(yz[:,0]<0.09)
gy,gz=np.gradient(A)
pts=yz[m]; ii=best[m]
for k in range(0,len(pts),6):
    a,b=ii[k].astype(int); nv=np.array([gy[a,b],gz[a,b]]); nv/=np.linalg.norm(nv)+1e-9
    print(f'{pts[k,0]:+.4f} {pts[k,1]:.4f}  n=({nv[0]:+.2f},{nv[1]:+.2f})')
