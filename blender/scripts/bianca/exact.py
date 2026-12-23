import bpy,numpy as np,json,time
from mathutils.bvhtree import BVHTree
t0=time.time()
P=np.load('/workspace/project2/bianca_repair/work/cache/b_rm_P.npy'); T=np.load('/workspace/project2/bianca_repair/work/cache/b_rm_T.npy')
bvh=BVHTree.FromPolygons(P.tolist(),T.tolist())
g=json.load(open('/workspace/project2/bianca_repair/work/grid.json')); lo=np.array(g['lo']); h=g['h']; n=tuple(g['n'])
band=np.load('/workspace/project2/bianca_repair/work/cache/b_band.npy')
I=np.unravel_index(band,n); C=np.stack([lo[k]+(I[k]+0.5)*h for k in range(3)],1)
D=np.empty(len(band),np.float32); fn=bvh.find_nearest
for k,p in enumerate(C.tolist()):
    r=fn(p,0.02); D[k]=r[3] if r[3] is not None else 0.02
np.save('/workspace/project2/bianca_repair/work/cache/b_bandD.npy',D); print('exact done',time.time()-t0)
