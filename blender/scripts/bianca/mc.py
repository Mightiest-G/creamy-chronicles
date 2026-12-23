import numpy as np, json, sys, time
from skimage import measure
t0=time.time()
src=sys.argv[1]; out=sys.argv[2]; sig=float(sys.argv[3]) if len(sys.argv)>3 else 0
g=json.load(open('/workspace/project2/bianca_repair/work/grid.json')); lo=np.array(g['lo']); h=g['h']
s=np.load(src)
if sig>0:
    from scipy import ndimage as ndi
    s=ndi.gaussian_filter(s,sig)
v,f,nrm,_=measure.marching_cubes(s,level=0.0,spacing=(h,h,h),allow_degenerate=False)
v=v+lo+0.5*h
# skimage orientation: ensure outward normals (gradient points to +s = outside)
np.savez(out,v=v.astype(np.float32),f=f.astype(np.int32))
print('mc',len(v),len(f),time.time()-t0)
